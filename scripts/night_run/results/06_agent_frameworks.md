# 06_agent_frameworks

Status: **partial** (2 of 4 frameworks installed and verified, 2 adapters added, LangChain/LangGraph verified)
Start 00:51, end ~01:05 (2026-12-13).

## Done
- Dry-run of each package:
  - `langchain-openai`: **conflict** - needs langchain-core >= 1.9, constraints pin 1.2.19. Skipped.
  - `crewai`: **conflict** - needs `json5~=0.10.0` (plus others). Skipped; its adapter stays unverified (docstring updated).
  - `openai-agents` 0.27.0: installed.
  - `google-adk` 1.10.0: installed (see incident below).
- New adapters: `code/common/framework/openai_agents_adapter.py` (`OpenAIAgentsAdapter`,
  built from base_url+model via `OpenAIChatCompletionsModel`, tracing off) and
  `code/common/framework/google_adk_adapter.py` (`GoogleADKAdapter`, `LlmAgent` + `LiteLlm`
  + `InMemoryRunner`). Both run against Ollama `qwen2.5:0.5b`.
- Live tests `test/functional/integration_test/test_framework_adapters_live.py` (8 tests, all pass,
  skip when framework/Ollama/model is missing): LangChain (ChatOllama chain via langchain-ollama,
  and prompt+platform LLM), LangGraph (compiled graph, and built from platform LLM), OpenAI Agents
  (from URL, given agent), Google ADK. The existing LangChain/LangGraph adapters needed no code
  change; docstrings now say "verified against ... on 2026-12-13".
- Together with `test_framework_adapters.py`: 22 passed, 1 skipped. Pylint 10.00/10 on new files.

## Incident (restored)
Installing google-adk wrote ~2400 files into the Back-End venv through the symlinked
`google/cloud` and `opentelemetry/exporter` (google-cloud-* packages, GCP exporters, `google/cloud/version.py`).
The BE had no google-cloud packages (no dist-info), so the new entries were deleted; the original
content (`common_resources*`, `extended_operations*`, `location`) is untouched. Here both directories became
real directories with linked children and the google-cloud-* packages were reinstalled
(`--force-reinstall --no-deps`). A final `find -newer` on the BE venv shows no new non-pyc files (only
directory mtimes and `sqlalchemy/ext/asyncio/__pycache__` from an import). Documented in PYTHON_VERSIONS.md.

## Skipped
- CrewAI, langchain-openai (conflicts above). LangChain verified through `langchain-ollama` instead.
- No tool-calling tests (small model); no Docker used.

## Packages installed
openai-agents 0.27.0; google-adk 1.10.0 with google-cloud-* (aiplatform 1.148.1, bigquery, logging,
storage 2.19.0, ...), google-genai 1.75.0, authlib, absolufy-imports, proto-plus, opentelemetry GCP exporters.

## Commit
See `git log` (feat(frameworks) commit and the chore(night-run) result commit).

## Follow-ups
In TODO.md ("Follow-ups from the 2026-12-13 night run").
