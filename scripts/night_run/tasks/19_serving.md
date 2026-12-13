G13: serving ai_algorithms over HTTP.
- `code/backend/ui_layer/rest/ai_algorithms_api_server.py`: FastAPI app exposing the same
  operations as the CLI from `ai_algorithms_cli.py` (reuse its functions): /ocr (upload),
  /translate, /zero-shot, /keywords, /analyze, /kg-query, /methods; OpenAPI docs at /docs.
  Bind 127.0.0.1 by default; say clearly in the module docstring and README that there is
  no authentication.
- Tests with FastAPI's TestClient (offline, operations faked) plus one integration test per
  endpoint that skips when the model is not cached.
- BentoML and Ray: dry-run only; record whether they install, do not integrate tonight.
