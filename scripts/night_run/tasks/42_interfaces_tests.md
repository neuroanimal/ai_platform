TODO "Interfaces and access":
- MCP: kiro-cli's non-interactive mode disables MCP here, so verify the server with the official
  `mcp` client over stdio (spawn `python -m ...ai_algorithms_mcp_server`, list tools, call keywords and
  available_methods) as an integration test; write the exact `~/.kiro/settings/mcp.json` snippet into
  the README (do NOT edit the user's settings).
- Chat tools: an integration test where a real local model (`qwen3:4b-instruct`, best tool caller in
  run 35) drives the browser-chat agent and calls one algorithm tool (keywords); skip without Ollama.
- Streamlit OCR page: run it on a real image via AppTest by injecting the upload (or factor the page
  logic into a function and test that); record what could not be driven.