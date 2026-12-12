G3: FastMCP server exposing ai_algorithms.
- Install `fastmcp` (dry-run first). Create `code/backend/ui_layer/mcp/ai_algorithms_mcp_server.py`
  exposing the same operations as the CLI from task 02 (ocr, translate, zero_shot,
  keywords, analyze, kg_query) plus `available_methods` (AIAlgorithmsAPI.get_available_methods).
  If task 02's CLI exists, reuse its functions instead of duplicating logic.
- Runnable as `python -m ...` over stdio. Add a short README section how to register it
  in kiro-cli / Claude Desktop (`mcp.json` snippet).
- Test with FastMCP's in-memory client (no network): list tools, call two of them.
