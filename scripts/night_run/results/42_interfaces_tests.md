# 42_interfaces_tests

Status: done. Start 08:30, end 08:33 (2026-12-14).

## Done
New `test/functional/integration_test/test_interfaces_live.py` (3 tests, all passed, 18 s):
- MCP: spawns `python -m ...ai_algorithms_mcp_server` over stdio, official `mcp` 2.3.0 client; lists tools, calls `keywords` and `available_methods`. mcp 2.x uses snake_case (`is_error`, `structured_content`); the test accepts both 1.x and 2.x.
- Chat: `ChatService(Skills(algorithms=True))` in agent mode with real `ollama:qwen3:4b-instruct`; asserts `extract_keywords` is in `tools_used`. Skips without that model.
- Streamlit OCR: AppTest 1.68 `FileUploader.set_value` injects a generated PNG; real Tesseract reads "Hello world"; no page refactor needed.
- README: MCP line now says it is verified over stdio (the mcp.json snippet was already there; user's settings not touched). TODO.md "Interfaces and access" updated.

## Not driven
Registration in a real kiro-cli session; chat tools other than keywords (translate, classify, analyze, ocr); the Streamlit documents page; easyocr/paddleocr/TrOCR engines; real browser rendering.

## Other
No packages installed, nothing downloaded, no Docker. Pylint on the test file: only import-error artefacts of running pylint outside the package path (same as sibling tests); line length fixed.
Commit: f844c46 (result file committed separately).
