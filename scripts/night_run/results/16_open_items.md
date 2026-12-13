# 16_open_items - result

Status: done. Start 20:13, end about 20:40 (2026-12-13).

## Done
- 0a: `--model` for translate and zero-shot in `ai_algorithms_cli.py`, `operations.py` and the MCP tools (also returned in the result dict). `--engine` already exists for ocr; for translate and zero-shot the engine choice is `--backend` / `--method` (decision: no duplicate `--engine` option).
- 0b: `test/functional/integration_test/test_mcp_tools_models.py`: ocr (tesseract), translate (with and without model), zero_shot (embedding, nli, explicit model), keywords (yake, keybert), analyze (spaCy pl). 19 tests passed together with the CLI and MCP unit tests, none skipped (models are cached). Added a CLI test with `--model`.
- 0c: qdrant-client pinned `>=1.16.2,<1.17` in pyproject.toml (installed 1.16.2); server image `qdrant/qdrant:v1.16.2`. Live test passed with warnings as errors (no version warning). Docker command: `docker run -d --name aip-qdrant -p 6333:6333 qdrant/qdrant:v1.16.2` (container removed). `DEPLOY_MODE=STANDALONE` explained in the docstring of test_vectordb_live.py. Milvus not re-run.
- 0f: `plotnine_adapter.py`, `pyecharts_adapter.py`, `folium_adapter.py`, `great_tables_adapter.py` in code/common/visualization/ (Pylint 10.00). Decisions: folium reads x as latitude and y as longitude and accepts only `scatter`; great_tables shows the data as a table (.html, .tex); pyecharts writes .html and .json; plotnine .png/.svg/.pdf/.jpg. Tests render to pytest tmp_path (under /tmp). 49 passed.

## Skipped / not done
- Registry registration not changed (existing adapters are not auto-registered either).
- Pylint on CLI/MCP/test files reports only E0611 no-name-in-module (package mapping artefact, same as before my change).

## Packages installed
None. Docker image pulled: qdrant/qdrant:v1.16.2.

## Commit
7fe44a9

## Follow-ups
Registration in a real kiro-cli session; Milvus re-run; Lantern live run.
