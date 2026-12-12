G2: verify the existing agent framework adapters for real.
- Adapters in `code/common/framework/` (langchain, langgraph, crewai, autogpt, ...) were
  written without the libraries installed. Install `langchain-openai`, `crewai`,
  `openai-agents`, `google-adk` (dry-run each; record and skip conflicts).
- For each installed framework: a live integration test against Ollama
  (OpenAI-compatible endpoint http://127.0.0.1:11434/v1, model `qwen2.5:0.5b` or
  `gemma3:4b`) that builds a minimal agent/graph/crew and runs one task through the
  adapter. Fix the adapter where it does not match the real API; update its docstring
  ("verified against <package> <version> on <date>").
- Add adapters for OpenAI Agents SDK and Google ADK if installed.
