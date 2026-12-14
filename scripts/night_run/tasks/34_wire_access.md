TODO "Interfaces and access" items, no new packages:
- Wire `algorithms/` (greedy, knapsack, LCS, Viterbi), perceptron, RNN, CLIP, SimCLR, PII and
  documents into the CLI (`ai_algorithms_cli.py`), the MCP server and the REST API (reuse the CLI
  functions); Streamlit pages for PII and documents only. Tests like the existing ones.
- Add `LiteLLMAdapter` to the chat_service providers and the llm_benchmark provider maps.
- REST API: optional API-key header (`AIP_REST_API_KEY` env; when set, every request needs
  `X-API-Key`), default bind stays 127.0.0.1; tests for both modes.
- `.env.example`: comment out every placeholder line (`# NAME=`), since an empty
  `AZURE_OPENAI_ENDPOINT=` breaks DeepEval's pytest plugin. Record the `instructor --no-deps`
  exception (jiter pin) in `PYTHON_VERSIONS.md`.