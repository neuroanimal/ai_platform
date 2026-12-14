# 29_tool_calling_agents

Status: **done**. Start 02:01, end ~02:14 (2026-12-14).

## What was done
- New `code/common/framework/tool_probe.py` (`ToolProbe`: calculator + lookup that log every call,
  `run_case` times a run and appends a line to `AI_PLATFORM_TOOL_LOG`, default
  `/tmp/tool_calling_results.jsonl`). Pylint 10.00/10.
- `test/functional/integration_test/test_framework_adapters_live.py`: 5 new tests x 3 models
  (LangChain `create_agent`, LangGraph `create_react_agent`, OpenAI Agents SDK, Google ADK, PydanticAI),
  each driven through the platform adapter. Asserts that the tool's call log shows the call
  (not only an answer) and that the answer holds the value only the tool can give
  (1234 * 5678 = 7006652; access code of project Zephyr = ZX-4417, a made-up fact).
- `test/functional/integration_test/test_free_venv_live.py` (run with `.venv.ai-free`): same for
  CrewAI and langchain-openai (`ChatOpenAI` against Ollama `/v1`). `need_ollama` got an optional model argument.
- Models via `AI_PLATFORM_TOOL_MODELS` (default `llama3.1:8b,qwen3:4b-instruct,qwen2.5:3b`); a test skips when
  the model, framework or Ollama is missing.
- Results: 15 + 6 tests passed (ai313: 15 passed; free venv: 6 passed in 49 s). Nothing failed,
  so no failure is hidden: every one of the 42 runs called the tool and answered correctly.

## Table (framework x model; tool called / correct answer / seconds)
Seconds include a model load when the model was not yet in memory (first run of each model, e.g. the
18.8 s LangChain llama3.1:8b), so compare frameworks only roughly.

| framework | model | calculator: called / correct / s | lookup: called / correct / s |
|---|---|---|---|
| LangChain | llama3.1:8b | yes / yes / 18.8 | yes / yes / 4.5 |
| LangChain | qwen3:4b-instruct | yes / yes / 10.7 | yes / yes / 1.8 |
| LangChain | qwen2.5:3b | yes / yes / 12.7 | yes / yes / 1.9 |
| LangGraph | llama3.1:8b | yes / yes / 3.5 | yes / yes / 4.2 |
| LangGraph | qwen3:4b-instruct | yes / yes / 2.4 | yes / yes / 1.9 |
| LangGraph | qwen2.5:3b | yes / yes / 2.6 | yes / yes / 1.9 |
| OpenAIAgents | llama3.1:8b | yes / yes / 5.0 | yes / yes / 4.3 |
| OpenAIAgents | qwen3:4b-instruct | yes / yes / 4.1 | yes / yes / 1.9 |
| OpenAIAgents | qwen2.5:3b | yes / yes / 3.5 | yes / yes / 1.9 |
| GoogleADK | llama3.1:8b | yes / yes / 8.4 | yes / yes / 3.2 |
| GoogleADK | qwen3:4b-instruct | yes / yes / 4.6 | yes / yes / 1.9 |
| GoogleADK | qwen2.5:3b | yes / yes / 3.2 | yes / yes / 1.9 |
| PydanticAI | llama3.1:8b | yes / yes / 4.4 | yes / yes / 4.3 |
| PydanticAI | qwen3:4b-instruct | yes / yes / 3.6 | yes / yes / 1.9 |
| PydanticAI | qwen2.5:3b | yes / yes / 3.4 | yes / yes / 2.0 |
| LangChain-openai | llama3.1:8b | yes / yes / 5.8 | yes / yes / 4.1 |
| LangChain-openai | qwen3:4b-instruct | yes / yes / 2.4 | yes / yes / 1.9 |
| LangChain-openai | qwen2.5:3b | yes / yes / 2.6 | yes / yes / 2.1 |
| CrewAI | llama3.1:8b | yes / yes / 8.2 | yes / yes / 4.7 |
| CrewAI | qwen3:4b-instruct | yes / yes / 5.0 | yes / yes / 2.2 |
| CrewAI | qwen2.5:3b | yes / yes / 3.8 | yes / yes / 1.9 |

Raw lines: `/tmp/tool_calling_results.jsonl` (not kept after reboot; the table above is the record).

## Skipped / notes
- Only two simple tools and one question per tool; this shows the wiring works, not that small models
  are reliable agents. Temperature 0. No paid API, no Docker, no package installed, no download.
- The calculator uses a restricted `eval` (digits and operators only), marked with a pylint disable.
- `.venv.ai313` also has `langchain_openai` importable now; the free-venv test remains the one with its own pins.

## Packages installed
None.

## Follow-ups
- Harder cases (two tools in one question, wrong tool offered, tool error) and the smaller models
  (`qwen2.5:1.5b`, `llama3.2:3b`) to find where tool calling breaks.
