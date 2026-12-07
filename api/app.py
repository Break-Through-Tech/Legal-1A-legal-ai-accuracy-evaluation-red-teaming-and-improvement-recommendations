"""HTTP API for the website: check a filing and return the report.

    uvicorn api.app:app            (from the repository root)

Endpoints
    GET  /health                     corpus loaded and ready
    POST /check/file?type=docx       body = the file's raw bytes (docx, pdf or txt)
    POST /check/text                 body = {"text": "..."}

Both /check endpoints return citation_extractor.check's report as JSON.
Errors return {"error": {"code", "message"}}; the message is written for the
person using the website and is safe to show as is.

Privacy: nothing is stored. Files are read into memory, never written to
disk (the raw-body upload avoids multipart parsing, which spools large files
to a temporary file), and the file name is never sent, only its type. Logs
hold sizes, timings and verdicts, never document text.

Settings come from environment variables; see Settings below.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
import time
from collections import deque
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

ROOT = Path(__file__).resolve().parents[1]
try:
    import citation_extractor  # noqa: F401  (installed, or on PYTHONPATH)
except ImportError:
    sys.path.insert(0, str(ROOT / "src"))

from citation_extractor.check import (  # noqa: E402
    SUPPORTED_TYPES,
    UnreadableDocument,
    check_paragraphs,
    check_text,
    load_checker,
    read_paragraphs,
)

log = logging.getLogger("citation_check.api")


def _env_list(name: str, default: str) -> list[str]:
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


@dataclass
class Settings:
    corpus_dir: Path = field(default_factory=lambda: Path(os.environ.get("CORPUS_DIR", ROOT / "data" / "corpus")))
    # The website's origin(s), comma-separated.
    allowed_origins: list[str] = field(default_factory=lambda: _env_list(
        "ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000"))
    max_upload_bytes: int = field(default_factory=lambda: int(float(os.environ.get("MAX_UPLOAD_MB", "25")) * 1024 * 1024))
    # Applies to pasted text and to the text read from an uploaded file.
    max_text_chars: int = field(default_factory=lambda: int(os.environ.get("MAX_TEXT_CHARS", "200000")))
    # Check requests open at once (uploading, waiting or checking). Each holds
    # its whole body in memory, so this bounds memory at about
    # max_in_flight x max_upload_bytes; more are turned away with 503.
    max_in_flight: int = field(default_factory=lambda: int(os.environ.get("MAX_IN_FLIGHT", "8")))
    # A check that takes longer than this returns 504.
    check_timeout_seconds: float = field(default_factory=lambda: float(os.environ.get("CHECK_TIMEOUT_SECONDS", "30")))
    # Checks run at once (each uses one CPU); more wait up to queue_wait_seconds, then get 503.
    max_concurrent_checks: int = field(default_factory=lambda: int(os.environ.get("MAX_CONCURRENT_CHECKS", "2")))
    queue_wait_seconds: float = field(default_factory=lambda: float(os.environ.get("QUEUE_WAIT_SECONDS", "10")))
    # Per client: at most rate_limit checks in any rate_window_seconds.
    rate_limit: int = field(default_factory=lambda: int(os.environ.get("RATE_LIMIT", "30")))
    rate_window_seconds: float = field(default_factory=lambda: float(os.environ.get("RATE_WINDOW_SECONDS", "600")))
    # Read the client address from X-Forwarded-For. Only behind a proxy you control.
    trust_proxy_headers: bool = field(default_factory=lambda: os.environ.get("TRUST_PROXY_HEADERS", "") == "1")


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


class TooLong(Exception):
    """The document's text is over max_text_chars."""


BUSY = "The service is busy. Please try again in a minute."
PASTE_TIP = "Open the file, copy all of its text, and choose “Paste text instead.”"


class RateLimiter:
    """At most `limit` events per client in any `window` seconds, kept in memory."""

    # How often idle clients are forgotten. With the default 10-minute window,
    # an address is held at most about 11 minutes after its last check
    # (the privacy page says "about 10 minutes").
    SWEEP_SECONDS = 60

    def __init__(self, limit: int, window: float):
        self.limit, self.window = limit, window
        self.events: dict[str, deque] = {}
        self.last_sweep = 0.0

    def allow(self, client: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        if now - self.last_sweep >= self.SWEEP_SECONDS:  # forget idle clients
            self.events = {k: v for k, v in self.events.items() if v and v[-1] > now - self.window}
            self.last_sweep = now
        times = self.events.setdefault(client, deque())
        while times and times[0] <= now - self.window:
            times.popleft()
        if len(times) >= self.limit:
            return False
        times.append(now)
        return True


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    state: dict = {}

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Load the corpus once; every check reuses it.
        state["checker"] = await run_in_threadpool(load_checker, settings.corpus_dir)
        state["slots"] = asyncio.Semaphore(settings.max_concurrent_checks)
        state["limiter"] = RateLimiter(settings.rate_limit, settings.rate_window_seconds)
        state["in_flight"] = 0
        yield
        state.clear()

    app = FastAPI(title="Alaska citation check", lifespan=lifespan, docs_url=None, redoc_url=None)

    # Middleware added later wraps earlier ones: CORS is outermost, so every
    # response, the in-flight refusal included, carries the CORS headers.
    @app.middleware("http")
    async def limit_in_flight(request: Request, call_next):
        # Refuse before reading the body, so waiting uploads can't use up memory.
        if not request.url.path.startswith("/check/") or "in_flight" not in state:
            return await call_next(request)
        if state["in_flight"] >= settings.max_in_flight:
            return JSONResponse({"error": {"code": "busy", "message": BUSY}}, status_code=503)
        state["in_flight"] += 1
        try:
            return await call_next(request)
        finally:
            state["in_flight"] -= 1

    @app.middleware("http")
    async def privacy_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @app.exception_handler(ApiError)
    async def api_error(request: Request, exc: ApiError):
        return JSONResponse({"error": {"code": exc.code, "message": exc.message}}, status_code=exc.status)

    def client_id(request: Request) -> str:
        if settings.trust_proxy_headers:
            forwarded = request.headers.get("x-forwarded-for", "")
            if forwarded:
                return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    async def read_body(request: Request, limit: int, too_large: str) -> bytes:
        """The request body, refusing it as soon as it passes `limit` bytes."""
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > limit:
            raise ApiError(413, "too_large", too_large)
        chunks, size = [], 0
        async for chunk in request.stream():
            size += len(chunk)
            if size > limit:
                raise ApiError(413, "too_large", too_large)
            chunks.append(chunk)
        return b"".join(chunks)

    async def run_check(request: Request, kind: str, size: int, fn, *args) -> JSONResponse:
        """Rate-limit, queue and time-limit one check; map failures to user messages."""
        if not state["limiter"].allow(client_id(request)):
            raise ApiError(429, "rate_limited", "Too many checks in a short period. Please wait a few minutes and try again.")

        slots: asyncio.Semaphore = state["slots"]
        try:
            await asyncio.wait_for(slots.acquire(), settings.queue_wait_seconds)
        except TimeoutError:
            raise ApiError(503, "busy", BUSY)

        started = time.perf_counter()
        task = asyncio.ensure_future(run_in_threadpool(fn, *args))
        # The slot is freed when the work really ends, even after a timeout,
        # so a stuck check still counts against the CPU budget.
        task.add_done_callback(lambda _: slots.release())
        try:
            report = await asyncio.wait_for(asyncio.shield(task), settings.check_timeout_seconds)
        except TimeoutError:
            log.warning("check timed out kind=%s bytes=%d", kind, size)
            raise ApiError(504, "timeout", "This document took too long to check. Please try a shorter document.")
        except TooLong:
            log.info("check too long kind=%s bytes=%d", kind, size)
            raise ApiError(413, "too_long", too_long_message(settings.max_text_chars))
        except UnreadableDocument as exc:
            log.info("check unreadable kind=%s bytes=%d", kind, size)
            raise ApiError(400, "unreadable", str(exc))
        except Exception:
            log.exception("check failed kind=%s bytes=%d", kind, size)
            raise ApiError(500, "internal", "An unexpected error occurred. Please try again.")

        log.info("check ok kind=%s bytes=%d ms=%d verdict=%s", kind, size,
                 (time.perf_counter() - started) * 1000, report["summary"]["verdict"])
        return JSONResponse(report)

    @app.get("/health")
    async def health():
        ready = "checker" in state
        return JSONResponse({"status": "ok" if ready else "starting"}, status_code=200 if ready else 503)

    @app.post("/check/file")
    async def check_file(request: Request, type: str = ""):
        suffix = "." + type.lower().lstrip(".")
        if suffix not in SUPPORTED_TYPES:
            raise ApiError(415, "unsupported_type", "Upload a Word (.docx), PDF or text file.")
        limit_mb = settings.max_upload_bytes / (1024 * 1024)
        data = await read_body(request, settings.max_upload_bytes,
                               f"The file is too big. The limit is {limit_mb:g} MB. {PASTE_TIP}")
        if not data:
            raise ApiError(400, "empty", "The file is empty.")

        def check_upload() -> dict:
            paragraphs = read_paragraphs(data, "upload" + suffix)
            if sum(len(p) for p in paragraphs) > settings.max_text_chars:
                raise TooLong()
            return check_paragraphs(paragraphs, state["checker"])

        return await run_check(request, suffix[1:], len(data), check_upload)

    @app.post("/check/text")
    async def check_pasted_text(request: Request):
        # JSON is at most ~4 bytes per character after escaping.
        too_long = f"The text is too long. The limit is {settings.max_text_chars:,} characters."
        body = await read_body(request, settings.max_text_chars * 4 + 1024, too_long)
        try:
            text = json.loads(body).get("text")
        except (ValueError, AttributeError):
            text = None
        if not isinstance(text, str):
            raise ApiError(400, "bad_request", "Paste the text of your document.")
        if len(text) > settings.max_text_chars:
            raise ApiError(413, "too_large", too_long)
        return await run_check(request, "text", len(text), check_text, text, state["checker"])

    return app


def too_long_message(max_chars: int) -> str:
    pages = max_chars // 2000  # about 2,000 characters on a typed page
    return (f"This document is too long to check. The limit is about {pages} pages "
            f"({max_chars:,} characters). Try checking it in parts.")


app = create_app()
