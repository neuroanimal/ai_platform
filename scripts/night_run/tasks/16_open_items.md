Close the small open items 0a, 0b, 0c and 0f of TODO.md ("Next, in this order").
- 0a: `--model` (and `--engine` where it applies) options for zero-shot and translate in
  `code/backend/ui_layer/cli/ai_algorithms_cli.py`, passed through to the classes.
- 0b: model-dependent integration tests of the MCP tools ocr, translate, zero_shot,
  keywords, analyze in `test/functional/integration_test/` (skip when the model is not cached).
- 0c: pin the Qdrant client/server versions so they match (record which), and document
  `DEPLOY_MODE=STANDALONE` for Milvus 3.x in the vectordb test.
- 0f: visualization adapters for plotnine, pyecharts, folium and great_tables following the
  existing ones in `code/common/visualization/` (read `base.py` and one adapter first), with tests
  rendering to /tmp.
Tick each item off in TODO.md when done.
