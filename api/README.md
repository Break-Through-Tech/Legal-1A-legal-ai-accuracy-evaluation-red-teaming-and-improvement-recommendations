# Citation check API

The HTTP server behind the website. It wraps `citation_extractor.check` and stores nothing.

## Run

From the repository root:

```
python -m pip install -r api/requirements.txt
python -m uvicorn api.app:app --port 8000 --no-access-log
```

`GET /health` returns `{"status": "ok"}` once the corpus is loaded.

## Endpoints

| Request | Body | Returns |
|---|---|---|
| `POST /check/file?type=docx` (or `pdf`, `txt`) | the file's raw bytes | the report |
| `POST /check/text` | `{"text": "..."}` | the report |

The report format is documented at the top of `src/citation_extractor/check.py`.

From the browser:

```js
const type = file.name.split(".").pop();             // only the type is sent, never the name
const res = await fetch(`${API}/check/file?type=${type}`, { method: "POST", body: file });
const body = await res.json();                       // the report, or {error: {code, message}}
```

### Errors

Every error is `{"error": {"code", "message"}}`. The message is written for the user, so show it as is.

| Status | Code | When |
|---|---|---|
| 400 | `unreadable`, `empty`, `bad_request` | the file can't be read (scanned PDF, broken file) or the body is wrong |
| 413 | `too_large` | over `MAX_UPLOAD_MB`, or pasted text over `MAX_TEXT_CHARS` |
| 413 | `too_long` | an uploaded file whose text is over `MAX_TEXT_CHARS` |
| 415 | `unsupported_type` | not docx, pdf or txt |
| 429 | `rate_limited` | over `RATE_LIMIT` checks per `RATE_WINDOW_SECONDS` |
| 503 | `busy` | every check slot stayed full for `QUEUE_WAIT_SECONDS`, or `MAX_IN_FLIGHT` requests are already open |
| 504 | `timeout` | one check ran past `CHECK_TIMEOUT_SECONDS` |
| 500 | `internal` | a bug; the traceback is logged, without document text |

## Settings (environment variables)

| Variable | Default | |
|---|---|---|
| `ALLOWED_ORIGINS` | `http://localhost:5173,http://localhost:3000` | the website's origin(s) |
| `CORPUS_DIR` | `data/corpus` | |
| `MAX_UPLOAD_MB` | `25` | photos in a file count toward this, though only its text is checked |
| `MAX_TEXT_CHARS` | `200000` | pasted text, and the text read from an uploaded file (about 100 pages) |
| `MAX_IN_FLIGHT` | `8` | check requests open at once; each holds its file in memory, so memory use is up to about this × `MAX_UPLOAD_MB` |
| `CHECK_TIMEOUT_SECONDS` | `30` | |
| `MAX_CONCURRENT_CHECKS` | `2` | per worker process |
| `QUEUE_WAIT_SECONDS` | `10` | |
| `RATE_LIMIT` / `RATE_WINDOW_SECONDS` | `30` / `600` | per client, per worker process |
| `TRUST_PROXY_HEADERS` | off | set `1` only behind a proxy you control, so `X-Forwarded-For` is trusted |

## Privacy

- Uploads are read from the raw request body into memory. Multipart form uploads aren't used, because they spool files over 1 MB to a temporary file on disk.
- The browser sends the file type, never the file name.
- Logs record the type, size, time taken and verdict, never document text.
- Every response has `Cache-Control: no-store`.
- Run uvicorn with `--no-access-log`. Its access log would write every visitor's IP address, and the privacy page promises addresses are never written down.
- The rate limiter keeps IP addresses in memory only. It forgets an address about 10 minutes after that address's last check, as the privacy page says.

## Capacity

A typical check takes about 0.6 s and uses one CPU. Checks are CPU-bound Python, so one worker process runs about one at a time, whatever `MAX_CONCURRENT_CHECKS` is set to. To serve more people at once, run more processes, for example `python -m uvicorn api.app:app --workers 4 --no-access-log`. Each process holds its own copy of the corpus and its own rate-limit counts.

Measured: 200 benchmark documents sent four at a time to one worker finished in 133 s. The median response took 2.0 s and the slowest 7.2 s, including time spent waiting in the queue.

## End-to-end test

Sends all 200 benchmark documents through the API the way the website does, and checks the verdicts, that the API matches the library, pasted text, error cases and privacy headers. It fails if more corrupt documents are missed or more clean ones are flagged than today (103/103 caught, 8/97 clean documents flagged, 6 of them for real misquotes). It takes about 3 minutes.

```
python scripts/evaluate_website.py
```

Add `--url http://localhost:8000` to test a running server; start that server with `RATE_LIMIT=5000`, or it stops after 30 checks.
