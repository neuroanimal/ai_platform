# 69_chat_tools_all

Status: done. Start 10:57, end about 11:08 (2026-12-17).

## What was done
- Live tests in `test/functional/integration_test/test_interfaces_live.py`: the model
  `qwen3:4b-instruct` (Ollama, temperature 0) drives the chat agent for each tool. Each test asserts
  the tool is in `tools_used` and that the answer is correct. They skip without Ollama or the library.
- Decision: the chat had no PII or documents tool, so I added two, add-only, in
  `code/backend/service_layer/macro/chat/algorithm_tools.py`: `detect_pii` (text only) and
  `document_to_markdown` (workspace only, path confined to the root like `ocr_image`).
  The unit test that pins the tool names without a root was updated for `detect_pii`.
- OCR test uses a generated PNG (Tesseract) in a tmp workspace, documents test a generated HTML file.

## Per tool (single run, `pytest -s`, TOOLRESULT lines)
| tool | called | correct | seconds |
|---|---|---|---|
| translate_text | yes | yes | 19.0 |
| classify_text | yes | yes | 10.6 |
| analyze_text | yes | yes | 16.1 |
| detect_pii | yes | yes | 16.9 |
| ocr_image | yes | yes | 21.5 |
| document_to_markdown | yes | yes | 20.2 |

Correctness checks are loose substring checks on the answer (e.g. "how are you", "sport", lemma "pić",
"2026", "zebra report"). Morfeusz was not exercised separately (analyze with Polish language, spaCy path).
Seconds include model loading in the first call of each process; one run only, so timings vary.

## Other
- 16 CLI/tool unit tests pass, pylint 10.00/10 on algorithm_tools.py.
- No packages installed, no downloads, no Docker.
- Follow-up: add `detect_pii` and `document_to_markdown` to the chat README tool list and to
  `scripts/build_verified.py` rows.
