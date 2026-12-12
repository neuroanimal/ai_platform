# 03_mcp_server

- Status: done
- Start 00:32, end about 00:42 (CET, 2026-12-13)
- Done: `code/backend/ui_layer/mcp/ai_algorithms_mcp_server.py` (FastMCP, stdio, banner off so stdout is clean JSON-RPC). Tools: ocr, translate, zero_shot, keywords, analyze, kg_query (all reuse `ai_algorithms.operations`, the same functions as the CLI) and available_methods (AIAlgorithmsAPI.get_available_methods). Expected failures (ValueError, ImportError, OSError, RuntimeError) become ToolError.
- Verified: initialize handshake over stdio returns serverInfo ai-algorithms 4.2.9 on stdout; 4 tests pass with the in-memory Client (list tools, available_methods, kg_query, error cases).
- Not verified: ocr/translate/zero_shot/keywords/analyze with real models through MCP (no model-dependent tests added); registration in a real kiro-cli session. Both in TODO.md (0b).
- Decision: the package is named `ui_layer/mcp`, as required; `python -m` works, running the file directly would shadow the `mcp` library, so always use `-m`.
- Packages installed (dry-run first, only new packages, no constraint conflict): fastmcp 4.2.9, fastmcp-slim 4.2.9, aiofile, beartype, caio, cyclopts, exceptiongroup, joserfc, jsonref, jsonschema-path, openapi-pydantic, pathable, py-key-value-aio, pyperclip, rich-rst, uncalled-for. Back-End venv check (find -newer marker): nothing changed.
- Pylint: server module 10.00/10. The test file rates low (6.43) only because of import resolution through the hyphenated test directories; the existing test_ai_algorithms_cli.py rates 3.44 the same way.
- README section "MCP server (ai_algorithms)" with mcp.json snippet added.
- Commit: 94557a9 (not pushed)
