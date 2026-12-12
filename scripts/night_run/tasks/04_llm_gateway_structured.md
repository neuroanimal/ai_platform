G1: LLM gateway and typed outputs.
- Install `litellm`, `instructor`, `pydantic-ai` (dry-run each; skip a conflicting one).
- `code/common/llm/litellm_adapter.py`: an LLM adapter like the others in that folder
  (read `base.py`, `openai_compatible_adapter.py`, `chat_result.py` first); model names
  like `ollama/qwen2.5:0.5b`. Register it where the others are registered.
- `code/common/llm/structured_output.py`: `structured_output(llm_or_base_url, model,
  pydantic_model, prompt)` via Instructor against an OpenAI-compatible endpoint
  (Ollama /v1), with retries on validation errors.
- PydanticAI: a framework adapter in `code/common/framework/` following
  `framework_support.py` (agent with a typed result, Ollama via OpenAI-compatible provider).
- Live tests against Ollama (skip when it is not running), unit tests with fakes.
- Do not call paid APIs; there are no keys.
