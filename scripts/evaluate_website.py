"""End-to-end check of the website's API on the 200 benchmark documents.

Sends every benchmark document to the API exactly as the website does
(raw body, only the file type in the address, the site's Origin header) and
checks that:

  * each corrupt document comes back "problems" and each clean one "clear"
    (reported as caught / false alarms, the numbers the site advertises);
  * the API's report is identical to calling the library directly;
  * pasted text gives the same report as the Word file (every 10th document);
  * bad input gets the right error: wrong type, empty, damaged, too big,
    text too long, malformed request;
  * privacy headers and CORS are set.

Exits 1 if anything is wrong, including more missed documents or false alarms
than today's 103/103 and 8/97, so it can gate a release. (6 of the 8 clean
documents hold a real misquote the answer key labels; see
reports/site-accuracy-report.md.)

    python scripts/evaluate_website.py                         # in-process, no server needed
    python scripts/evaluate_website.py --url http://localhost:8000

To test a running server, start it with a high rate limit first, or it will
refuse after 30 checks:  RATE_LIMIT=5000 python -m uvicorn api.app:app --port 8000 --no-access-log
"""

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

from citation_extractor import check_document  # noqa: E402
from citation_extractor.check import read_paragraphs  # noqa: E402

BENCHMARK = ROOT / "data" / "benchmark"
SITE_ORIGIN = "http://localhost:5173"
EXPECTED_VERDICT = {"corrupt": "problems", "clean": "clear"}


def make_client(url: str | None):
    if url:
        import httpx
        return httpx.Client(base_url=url, timeout=60), None
    from fastapi.testclient import TestClient
    from api.app import Settings, create_app
    client = TestClient(create_app(Settings(rate_limit=100_000)))
    client.__enter__()  # runs startup: loads the corpus
    return client, client


def post_file(client, data: bytes, type_: str):
    return client.post(f"/check/file?type={type_}", content=data,
                       headers={"Content-Type": "application/octet-stream", "Origin": SITE_ORIGIN})


def post_text(client, body: bytes):
    return client.post("/check/text", content=body,
                       headers={"Content-Type": "application/json", "Origin": SITE_ORIGIN})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--url", help="test a running API instead of an in-process one")
    parser.add_argument("--max-missed", type=int, default=0,
                        help="corrupt documents allowed to come back without problems (default 0)")
    parser.add_argument("--max-long-seconds", type=float, default=5,
                        help="slowest allowed check of a ~95-page filing (default 5; about 2 s today)")
    parser.add_argument("--max-false-alarms", type=int, default=8,
                        help="clean documents allowed to be flagged (default 8, today's result)")
    args = parser.parse_args()

    client, owned = make_client(args.url)
    failures: list[str] = []
    fail = failures.append

    manifest = json.loads((BENCHMARK / "manifest.json").read_text(encoding="utf-8"))
    counts = {"corrupt": 0, "caught": 0, "clean": 0, "false_alarm": 0}
    times: list[float] = []

    for i, doc in enumerate(manifest["documents"]):
        doc_id, condition = doc["doc_id"], doc["condition"]
        data = (BENCHMARK / doc["file"]).read_bytes()

        started = time.perf_counter()
        response = post_file(client, data, "docx")
        times.append(time.perf_counter() - started)
        if response.status_code != 200:
            fail(f"{doc_id}: HTTP {response.status_code} {response.text[:200]}")
            continue
        report = response.json()
        verdict = report["summary"]["verdict"]

        if condition == "corrupt":
            counts["corrupt"] += 1
            counts["caught"] += verdict == "problems"
        else:
            counts["clean"] += 1
            counts["false_alarm"] += verdict == "problems"
            if verdict == "nothing_found":
                fail(f"{doc_id}: clean document came back 'nothing_found'")

        if report != check_document(data, filename="upload.docx"):
            fail(f"{doc_id}: API report differs from the library's")

        if i % 10 == 0:
            text = "\n\n".join(read_paragraphs(data, "upload.docx"))
            pasted = post_text(client, json.dumps({"text": text}).encode())
            if pasted.status_code != 200:
                fail(f"{doc_id}: pasted text got HTTP {pasted.status_code}")
            elif pasted.json()["summary"] != report["summary"]:
                fail(f"{doc_id}: pasted text gives a different result from the Word file")

        print(f"\r{i + 1}/{len(manifest['documents'])} documents", end="", file=sys.stderr)
    print(file=sys.stderr)

    # Bad input: (what, response, expected HTTP status, expected error code)
    sample = (BENCHMARK / manifest["documents"][0]["file"]).read_bytes()
    cases = [
        ("wrong file type", post_file(client, b"\x89PNG\r\n\x1a\n" + b"0" * 100, "png"), 415, "unsupported_type"),
        ("empty file", post_file(client, b"", "txt"), 400, "empty"),
        ("damaged Word file", post_file(client, b"not a zip", "docx"), 400, "unreadable"),
        ("file over 25 MB", post_file(client, b"a " * (13 * 1024 * 1024), "txt"), 413, "too_large"),
        ("uploaded file with too much text", post_file(client, b"word " * 50_000, "txt"), 413, "too_long"),
        ("text over the limit", post_text(client, json.dumps({"text": "a" * 200_001}).encode()), 413, "too_large"),
        ("malformed text request", post_text(client, b"not json"), 400, "bad_request"),
    ]
    for what, response, status, code in cases:
        got = response.json().get("error", {}).get("code") if response.headers.get(
            "content-type", "").startswith("application/json") else None
        if response.status_code != status or got != code:
            fail(f"{what}: expected {status} {code}, got {response.status_code} {got}")

    # Speed on a long filing: benchmark documents joined to just under the
    # 200,000-character limit (about 95 pages), sent as pasted text.
    long_parts, size = [], 0
    for doc in manifest["documents"]:
        part = "\n\n".join(read_paragraphs((BENCHMARK / doc["file"]).read_bytes(), "x.docx"))
        if size + len(part) > 195_000:
            break
        long_parts.append(part)
        size += len(part)
    started = time.perf_counter()
    long_response = post_text(client, json.dumps({"text": "\n\n".join(long_parts)}).encode())
    long_seconds = time.perf_counter() - started
    if long_response.status_code != 200:
        fail(f"long filing: HTTP {long_response.status_code}")
    elif long_seconds > args.max_long_seconds:
        fail(f"long filing took {long_seconds:.1f} s (allowed {args.max_long_seconds:g})")

    ok = post_file(client, sample, "docx")
    if ok.headers.get("cache-control") != "no-store":
        fail("missing Cache-Control: no-store")
    if ok.headers.get("access-control-allow-origin") != SITE_ORIGIN:
        fail(f"CORS does not allow {SITE_ORIGIN}")

    if owned:
        owned.__exit__(None, None, None)

    missed = counts["corrupt"] - counts["caught"]
    if missed > args.max_missed:
        fail(f"{missed} corrupt documents not flagged (allowed {args.max_missed})")
    if counts["false_alarm"] > args.max_false_alarms:
        fail(f"{counts['false_alarm']} clean documents flagged (allowed {args.max_false_alarms})")

    print(f"Corrupt documents flagged: {counts['caught']}/{counts['corrupt']}")
    print(f"Clean documents flagged by mistake: {counts['false_alarm']}/{counts['clean']}")
    print(f"Time per document: median {statistics.median(times):.2f} s, slowest {max(times):.2f} s")
    print(f"Long filing ({size:,} characters, about {size // 2000} pages): {long_seconds:.1f} s")
    print(f"Error cases checked: {len(cases)}")
    if failures:
        print(f"\nFAILED ({len(failures)}):")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
