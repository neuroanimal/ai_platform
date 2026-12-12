# 02_cli_and_chat_tools

Status: done. Start 00:29, end about 00:50 (2026-12-13).

## Done
- `code/backend/service_layer/ai_algorithms/operations.py`: shared functions (ocr, translate, zero_shot, keywords, analyze, kg_query), used by both CLI and chat tools.
- `code/backend/ui_layer/cli/ai_algorithms_cli.py`: subcommands ocr, translate, zero-shot, keywords, analyze, kg-query; text or `-f file` (`-` = stdin); plain text, `--json`; exit 0 ok, 1 operation failed, 2 bad arguments. Checked by hand: keywords from outside the repo.
- `code/backend/service_layer/macro/chat/algorithm_tools.py`: tools translate_text, classify_text, extract_keywords, analyze_text; ocr_image and kg_query only when a workspace is set, and confined to it (path outside is refused).
- Wiring: `Skills.algorithms` flag (chat_service.py) and `--allow-algorithms` in chat_server.py (off by default; same pattern as `--allow-python`). Existing tools untouched.
- Tests: 16 unit tests (arguments, exit codes, dispatch, path confinement, Skills wiring; no models) and 6 integration tests, one per command. All 22 passed, none skipped here (tesseract, Marian pl-en, MiniLM cached). Also passed: test_agent_skills, test_chat_web, architecture_rule.
- Pylint 10.00/10 on the CLI; other new files 10.00 apart from import-error noise (package path not resolved by pylint in this venv, E0401/E0611 disabled).

## Decisions
- Chat file tools need a workspace, so the model cannot read arbitrary files.
- analyze for pl also returns Morfeusz forms; the spaCy pl model must be installed (the integration test skips otherwise; it ran, so it is present).
- Translate backend limited to marian/argos in the CLI (llm needs an adapter object).

## Skipped / not done
- No test of a live agent run calling the new tools through a real LLM.
- No CLI options for model names (TODO item 0a).

## Packages installed
None.

## Commit
e77fd87 (feat). Not pushed.
