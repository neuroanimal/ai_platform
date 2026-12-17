# 70_rest_hardening

Status: done. Start 11:02, end about 11:12 (2026-12-17).

## Done
- `code/backend/ui_layer/rest/ai_algorithms_api_server.py`: one middleware `guard_request`:
  - rate limit (in-memory token bucket per client address; `AIP_REST_RATE_LIMIT` per minute,
    default 600, 0 = off; `AIP_REST_RATE_BURST`), 429 + Retry-After; runs first so key guessing is throttled;
  - body size: Content-Length > `AIP_MAX_UPLOAD_MB` + 1 MB gives 413 before reading (same limit as
    task 61 `read_upload`); chunked bodies get 411;
  - key check: `AIP_REST_API_KEY` may be comma-separated; compared with every key by
    `hmac.compare_digest` without early exit; missing header 401 + `WWW-Authenticate`, wrong key 403;
  - CORS off; `AIP_REST_CORS_ORIGINS` lists allowed origins (read at import), `*` refused.
- `doc/SECURITY.md`, `TODO.md` updated.
- Tests: new `test_ai_algorithms_rest_hardening.py` (13 tests). Changed the existing wiring test:
  a wrong key is now 403 (was 401), by design of the task.
- Ran: hardening, api_server, wiring, security_input, api_server_live tests: 90 passed.

## Decisions
- Default rate limit 600/min is generous so local use is unaffected; no per-key bucket, per client address.
- Behind a reverse proxy every client shares the proxy address (documented); X-Forwarded-For is not trusted.
- Content-Length check only; a client that lies about it is still stopped by `read_upload` for files.
  JSON bodies without a limit other than Content-Length are not counted.
- Pylint: only import-errors from the repo's package-name layout (as for existing files); one inline disable.

## Packages installed
None. Commit: 29af6d4 (feat). Follow-ups: per-key rate limit, trusted proxy header option, real HTTP client test.
