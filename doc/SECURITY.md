# Security review (night run 61, 2026-12-17)

Scope: REST API, MCP server, Streamlit app, CLI, browser chat and its agent tools, document
loaders, pickle loading, subprocess calls, SPARQL / Wikimedia helpers. Method: reading the code
paths that take outside input, then a regression test for each fix
(`test/basic-structural/test_security_input.py`). Not covered: third-party libraries themselves
(MarkItDown, rdflib, trafilatura, FastAPI) and a dependency vulnerability scan.

Shared helpers: `code/common/util/safe_input.py` (`check_public_url`, `fetch_bytes`,
`read_upload`, `check_file_size`, `verify_sha256`, `redact`).

## Findings and fixes

| # | Finding | Severity | Fix | Test |
|---|---|---|---|---|
| 1 | `text.web.fetch_text` fetched any http(s) URL, followed redirects, no size limit (SSRF, e.g. `169.254.169.254`, loopback services) | high | host resolved, every address must be public; redirects followed by hand and re-checked; body capped at 50 MB | `test_private_urls_refused`, `test_redirect_to_private_is_refused`, `test_download_size_limit` |
| 2 | `text.documents.to_markdown` passed URLs, `file://` and `data:` to MarkItDown (SSRF and local file read through CLI, MCP, REST) | high | URLs are downloaded by `fetch_bytes` (same guard) into a temp file; `file:` and `data:` refused; local files size-checked | `test_fetch_text_and_documents_block_private` |
| 3 | `KnowledgeGraph.query` ran any SPARQL: `SERVICE <url>` (federated HTTP request) and `FROM <url or file>` made the engine fetch URLs or read files. Reachable from REST `/kg-query`, MCP and the chat agent tool `kg_query`, where the query text is written by a language model | high | `SERVICE`, `FROM`, `LOAD` refused outside string literals, IRIs and comments | `test_sparql_external_access_refused`, `test_sparql_normal_query_and_keyword_in_literal` |
| 4 | REST uploads were read whole into memory without a limit | medium | chunked read, `AIP_MAX_UPLOAD_MB` (default 50), HTTP 413 | `test_upload_and_file_limits`, `test_rest_upload_too_large_is_413` |
| 5 | Error text returned to clients (REST 422, MCP `ToolError`) and printed by `api_keys_cli` could carry a secret: providers echo part of the key in "Incorrect API key" bodies, and `requests` errors contain URLs with `?api_key=` | medium | `redact()` on those messages (key shapes, `Bearer`, `password=`, `user:pw@`, `?token=`) | `test_redact`, `test_rest_error_detail_is_redacted` |
| 6 | `PyTorchAdapter.load_model` used `torch.load` without `weights_only` (pickle, code execution from a model file) | medium | `weights_only=True` | `test_torch_load_uses_weights_only` |
| 7 | `joblib.load` in the scikit-learn and LightGBM adapters is pickle by nature | medium | cannot be made safe; optional `expected_sha256` argument pins the file; docs below | `test_verify_sha256` |
| 8 | Wikimedia helper accepted any endpoint, including private hosts | low | `check_public_url` on every request | covered by 1 |
| 9 | Julia adapter built code with f-strings from file names and columns (injection through `"`, `$()`) | low | `_jstr` escapes quotes, backslashes and `$`; `n` forced to int. `filter(condition)` stays Julia code by definition | `test_julia_string_escaping` |
| 10 | Chat server: non-numeric `Content-Length` raised `ValueError` in the handler thread | low | answered with 413 | `test_chat_bad_content_length_is_not_a_crash` |
| 11 | Polyglot pickle inspection read an archive member of any size | low | member over 512 MB reported as `OVERSIZE:` instead of read | none (guard only) |

## Checked and found sound

- **Shell injection**: no `shell=True` or `os.system` in `code/`. All subprocess calls
  (`cli_runner.run_tool`, YANG validation, the bubblewrap sandbox) take an argument list and have
  a timeout. LaTeX runs `latexmk`/`pdflatex` without `-shell-escape` (TeX's restricted mode).
- **Path traversal**: REST uses only the extension of an uploaded file name, never the name; the
  chat static handler requires `target.parent == static_dir`; workspace tools and the chat
  algorithm tools resolve the path and refuse anything outside the root (symlinks included).
- **Chat server**: loopback only unless `--allow-remote`, Host and Origin checked (DNS
  rebinding), JSON content type required, 1 MB body limit, CSP and `nosniff` headers.
- **REST key**: `AIP_REST_API_KEY` holds one key or several separated by commas; each request is
  compared with every key using `hmac.compare_digest` (no early exit). No `X-API-Key` header gives
  401 (with `WWW-Authenticate: ApiKey`), a wrong key gives 403.
- **REST rate limit**: in-memory token bucket per client address, `AIP_REST_RATE_LIMIT` requests per
  minute (default 600, `0` = off), burst `AIP_REST_RATE_BURST` (default min(rate, 60)); 429 with
  `Retry-After`. It runs before the key check, so key guessing is throttled. Buckets are per
  process and lost on restart; behind a reverse proxy all clients share the proxy's address.
- **REST body size**: `Content-Length` above `AIP_MAX_UPLOAD_MB` + 1 MB is refused with 413 before
  the body is read (the file itself is still counted by `read_upload`); chunked bodies get 411.
- **REST CORS**: off. `AIP_REST_CORS_ORIGINS` (comma-separated origins, read at start) enables it
  for those origins only, GET and POST, no credentials; `*` is refused. Tests:
  `test_ai_algorithms_rest_hardening.py`.
- **Polyglot models**: `pickle_globals` inspects with `pickletools.genops` without unpickling;
  `STACK_GLOBAL` is never treated as clean.
- **Timeouts**: every outgoing request in `code/` sets one (`requests`, `urlopen`, subprocess).

## What remains local-only by design

- REST, MCP, Streamlit and the chat have **no user authentication** (REST has an optional shared
  key). They bind to 127.0.0.1; anything else needs a reverse proxy with TLS and authentication.
- The MCP tools and CLI take **local file paths** from their caller (`ocr`, `clip`, `kg_query`,
  `documents`): the caller is the machine's user. Only the REST server (uploads) and the chat
  agent (workspace root) confine paths.
- **Streamlit** uploads use Streamlit's own limit (200 MB default; set `server.maxUploadSize`);
  the app is for local use.
- **`joblib`/pickle models**: load only files you created. Use `expected_sha256` for a file that
  came from elsewhere. PyTorch checkpoints are loaded weights-only.
- **LaTeX, Asymptote, MetaPost, Julia `filter`**: the source text is code and is trusted. TeX can
  read files (`\input`); do not feed them text from an untrusted party.
- `AIP_ALLOW_PRIVATE_URLS=1` switches the SSRF guard off for a deliberate use on a trusted
  network (e.g. a document server on the LAN).

## Open items

- DNS rebinding between `check_public_url` and the actual connection (time-of-check): closing it
  needs connecting to the resolved address; accepted for a local tool.
- `tool_probe*.calculator` uses `eval` with a character whitelist and empty builtins; `**` allows
  `9**9**9**9` (CPU/memory). Test probes only; replace with an `ast` evaluator if exposed.
- No dependency vulnerability scan (`pip-audit`) was run: it needs network (metered).
