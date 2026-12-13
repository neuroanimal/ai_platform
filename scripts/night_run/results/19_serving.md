# 19_serving

Status: done
Start 20:49, end about 20:56 (2026-12-13)
Commit: 35749ff (feat), result file in a following chore commit.

## Done
- `code/backend/ui_layer/rest/ai_algorithms_api_server.py` (+ `__init__.py`): FastAPI app,
  POST /ocr (multipart upload), /translate, /zero-shot, /keywords, /analyze,
  POST /kg-query (multipart Turtle upload), GET /methods; OpenAPI at /docs.
  Reuses `ai_algorithms.operations` (the same functions as the CLI).
  Expected failures (ValueError, ImportError, OSError, RuntimeError) -> HTTP 422 with message.
- Binds 127.0.0.1 by default (`--host`, `--port 8800`). "No authentication" stated in the module
  docstring, the OpenAPI description, the `--host` help and README.
- Tests: `test/basic-structural/static/basic_unit_test/backend/test_ai_algorithms_api_server.py`
  (9, TestClient, operations faked) and
  `test/functional/integration_test/test_ai_algorithms_api_server_live.py` (7, one per endpoint,
  skip when model/library/tesseract missing). All 16 passed here (none skipped: models are cached).
- Architecture rule tests pass. Pylint 10.00/10 for the new files when `E0401,E0611` are disabled
  (those two are artefacts of the `ai_platform` package alias; the existing MCP server shows them
  the same way if linted by path from the repo).

## Decisions
- Deviation from the CLI: /kg-query takes the Turtle as an upload, not a server path, and /ocr
  takes an upload written to a temp file (extension only from the client name, file deleted after
  the call). An HTTP endpoint that reads arbitrary server paths would be a file-disclosure hole.
- The `ai_algorithms_cli` itself was not changed; its functions live in `operations`, which is reused.

## BentoML and Ray (dry-run only, not integrated)
- `pip install --dry-run bentoml`: resolves only to **BentoML 0.5.3** (+ Cerberus, humanfriendly,
  pathlib2) - an ancient release, because the pip.conf constraints block the dependencies of the
  modern 1.x. Not usable; not installed.
- `pip install --dry-run ray`: would install **ray 2.61.0** with no conflicts. Not installed.
- Nothing installed tonight; the Back-End venv check found no modified files.

## Follow-ups
- If BentoML 1.x is wanted, find which constraint blocks it (`pip install --dry-run bentoml>=1.3`
  shows it) before deciding.
- No authentication: add an API key header before any non-local use.
