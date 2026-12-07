"""Tests for the HTTP API (api/app.py)."""

import json
import time
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from api.app import RateLimiter, Settings, create_app  # noqa: E402
from citation_extractor.check import check_document, load_checker  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "data" / "benchmark" / "documents" / "doc-0001.docx"


def _client(**overrides) -> TestClient:
    settings = Settings()
    for name, value in overrides.items():
        setattr(settings, name, value)
    return TestClient(create_app(settings))


@pytest.fixture(scope="module")
def client():
    with _client() as c:
        yield c


# ---------- rate limiter (no server) ----------

def test_rate_limiter_allows_up_to_limit_then_refuses():
    limiter = RateLimiter(limit=2, window=60)
    assert limiter.allow("a", now=0) and limiter.allow("a", now=1)
    assert not limiter.allow("a", now=2)
    assert limiter.allow("b", now=2)  # other clients are separate


def test_rate_limiter_forgets_idle_clients():
    limiter = RateLimiter(limit=5, window=600)
    limiter.allow("a", now=0)
    limiter.allow("b", now=700)  # a sweep runs: "a" has been idle longer than the window
    assert "a" not in limiter.events
    assert "b" in limiter.events


def test_rate_limiter_forgets_old_events():
    limiter = RateLimiter(limit=1, window=60)
    assert limiter.allow("a", now=0)
    assert limiter.allow("a", now=61)


# ---------- endpoints ----------

@pytest.mark.integration
def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.integration
def test_file_check_matches_library(client):
    response = client.post("/check/file?type=docx", content=DOC.read_bytes())
    assert response.status_code == 200
    expected = json.loads(json.dumps(check_document(DOC, checker=load_checker())))
    assert response.json() == expected
    assert response.json()["summary"]["verdict"] == "problems"


@pytest.mark.integration
def test_text_check(client):
    response = client.post("/check/text", json={"text": "Custody is governed by AS 25.24.946(a)."})
    assert response.status_code == 200
    assert response.json()["findings"][0]["status"] == "not_found"


@pytest.mark.integration
def test_responses_are_not_cached(client):
    response = client.post("/check/text", json={"text": "See AS 25.24.150."})
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"


@pytest.mark.integration
def test_unsupported_type(client):
    response = client.post("/check/file?type=rtf", content=b"x")
    assert response.status_code == 415
    assert response.json()["error"]["code"] == "unsupported_type"


@pytest.mark.integration
def test_unreadable_file_gives_user_message(client):
    response = client.post("/check/file?type=docx", content=b"not a word file")
    assert response.status_code == 400
    assert "Word file" in response.json()["error"]["message"]


@pytest.mark.integration
def test_empty_file(client):
    assert client.post("/check/file?type=pdf", content=b"").status_code == 400


@pytest.mark.integration
def test_bad_text_body(client):
    for body in (b"not json", b'{"text": 5}', b"[1]"):
        response = client.post("/check/text", content=body, headers={"content-type": "application/json"})
        assert response.status_code == 400, body


@pytest.mark.integration
def test_file_too_large():
    with _client(max_upload_bytes=1000) as c:
        response = c.post("/check/file?type=txt", content=b"a" * 1001)
    assert response.status_code == 413
    message = response.json()["error"]["message"]
    assert "too big" in message and "Paste text instead" in message


@pytest.mark.integration
def test_uploaded_file_with_too_much_text_is_refused():
    with _client(max_text_chars=10) as c:
        response = c.post("/check/file?type=txt", content=b"See AS 25.24.150 and more words.")
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "too_long"
    assert "in parts" in response.json()["error"]["message"]


@pytest.mark.integration
def test_too_many_open_requests_are_refused_with_cors():
    with _client(max_in_flight=0) as c:
        response = c.post("/check/text", json={"text": "See AS 25.24.150."},
                          headers={"Origin": "http://localhost:5173"})
        assert c.get("/health").status_code == 200  # only /check/ is limited
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "busy"
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_default_upload_limit_is_25_mb():
    assert Settings().max_upload_bytes == 25 * 1024 * 1024


@pytest.mark.integration
def test_text_too_long():
    with _client(max_text_chars=10) as c:
        response = c.post("/check/text", json={"text": "x" * 11})
    assert response.status_code == 413


@pytest.mark.integration
def test_rate_limit():
    with _client(rate_limit=1) as c:
        assert c.post("/check/text", json={"text": "See AS 25.24.150."}).status_code == 200
        response = c.post("/check/text", json={"text": "See AS 25.24.150."})
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "rate_limited"


@pytest.mark.integration
def test_timeout(monkeypatch):
    import api.app as module

    def slow(*args):
        time.sleep(0.5)

    monkeypatch.setattr(module, "check_text", slow)
    with _client(check_timeout_seconds=0.05) as c:
        response = c.post("/check/text", json={"text": "See AS 25.24.150."})
    assert response.status_code == 504


@pytest.mark.integration
def test_cors_allows_only_the_website(client):
    allowed = client.options("/check/text", headers={
        "origin": "http://localhost:5173", "access-control-request-method": "POST"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    other = client.options("/check/text", headers={
        "origin": "https://example.com", "access-control-request-method": "POST"})
    assert "access-control-allow-origin" not in other.headers
