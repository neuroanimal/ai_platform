# 04_llm_gateway_structured

Status: done
Start 00:34, end about 00:55 (2026-12-13).

## Done
- `code/common/llm/litellm_adapter.py` - `LiteLLMAdapter` (model names like `ollama/qwen2.5:0.5b`, `completion_fn` injectable, errors mapped to LLMError subclasses, tool calls parsed). Not a subclass of OpenAICompatibleAdapter (LiteLLM does its own transport).
- `code/common/llm/structured_output.py` - `structured_output(llm_or_base_url, model, pydantic_model, prompt, ...)` via Instructor (JSON mode, `max_retries` re-asks with the validation error). Accepts a URL or an initialized adapter.
- `code/common/framework/pydantic_ai_adapter.py` - `PydanticAIAdapter` (own agent, or built from `llm`/`base_url`+`model` via OpenAIChatModel/OpenAIProvider; typed `output_type`).
- Registration: the platform has no central registration of adapters (the registries are empty globals); registered where the others are, i.e. the table in `code/common/llm/README.md` (+ section on typed answers). Not added to chat_service Provider list.
- Tests: 17 unit tests with fakes (fake OpenAI server with real Instructor and PydanticAI, stand-in completion) and 3 live tests against Ollama. 34 passed, 1 skipped (unrelated LocalAI test) together with test_framework_adapters.py. Pylint 10.00/10 (import-error/no-name-in-module disabled: pylint cannot resolve the ai_platform package path).

## Findings
- PydanticAI: `output_mode` default is "native" (JSON schema enforced by the server). With Ollama, qwen2.5:3b and gemma3:4b FAILED in "prompted" and "tool" mode (gemma3 has no tool support, 400); llama3.1:8b worked in prompted. Documented in the adapter docstring.
- Instructor JSON mode worked on qwen2.5:3b (live test default model via AI_PLATFORM_OLLAMA_STRUCTURED_MODEL).
- Instructor returns objects that are not == to a freshly built model (private raw-response attribute); tests compare model_dump().

## Packages installed (dry-run first)
- litellm 1.83.0 (+fastuuid), pydantic-ai-slim 2.74.0 (+pydantic-graph, genai-prices, logfire-api): clean.
- instructor 1.18.0: dry-run ResolutionImpossible - it pins jiter<0.19, BE venv has jiter 0.19.0 (pinned in be_constraints.txt). Installed with --no-deps (the only conflicting dependency is that pin; all other requirements already satisfied). Works (tests pass); pip check reports "instructor requires jiter<0.19" - known, harmless so far.
- NOT installed: the full `pydantic-ai` meta package (pulls cohere, google-genai, mistralai, temporalio, logfire... - unnecessary; slim is enough, openai is already present).
- Back-End venv check (find -newer marker): nothing written.

## Skipped / follow-ups
- No paid APIs called. LiteLLM against Ollama is covered live with qwen2.5:0.5b (test skips if absent).
- Follow-up: add LiteLLMAdapter to chat_service Providers and to the llm_benchmark CLI provider maps; record the instructor/jiter --no-deps exception in PYTHON_VERSIONS.md.
- No Docker used.

Commit: 9d5f705
