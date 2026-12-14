# Tool calling, harder cases (framework x model x case)

Each cell: called the right tools and no decoy / correct answer / seconds. Ollama only, temperature 0, call log asserted. Cases: two_tools, wrong_tool, tool_error, no_tool.

## Per model

| Model | Right tool | Correct answer | Mean seconds |
|---|---|---|---|
| qwen3:4b-instruct | 20/20 | 16/20 | 3.6 |
| qwen2.5:3b | 20/20 | 15/20 | 2.7 |
| qwen2.5:1.5b | 18/20 | 13/20 | 2.9 |
| llama3.1:8b | 15/20 | 9/20 | 6.8 |
| llama3.2:3b | 15/20 | 7/20 | 3.3 |

## Per framework

| Framework | Model | two_tools | wrong_tool | tool_error | no_tool |
|---|---|---|---|---|---|
| LangChain | llama3.1:8b | yes / yes / 26.0s | yes / yes / 4.7s | yes / no / 2.1s | no / no / 4.0s |
| LangChain | qwen3:4b-instruct | yes / yes / 15.1s | yes / yes / 2.0s | yes / no / 1.5s | yes / yes / 0.3s |
| LangChain | qwen2.5:3b | yes / yes / 8.4s | yes / yes / 1.8s | yes / no / 1.1s | yes / yes / 0.2s |
| LangChain | llama3.2:3b | yes / yes / 11.9s | yes / no / 1.8s | yes / no / 1.2s | no / no / 1.5s |
| LangChain | qwen2.5:1.5b | yes / yes / 5.8s | yes / yes / 1.3s | yes / no / 0.8s | yes / yes / 0.2s |
| LangGraph | llama3.1:8b | yes / no / 8.2s | yes / yes / 4.9s | yes / no / 2.3s | no / no / 4.0s |
| LangGraph | qwen3:4b-instruct | yes / yes / 5.9s | yes / yes / 2.0s | yes / no / 1.5s | yes / yes / 0.3s |
| LangGraph | qwen2.5:3b | yes / yes / 5.7s | yes / yes / 1.8s | yes / no / 1.1s | yes / yes / 0.2s |
| LangGraph | llama3.2:3b | yes / yes / 4.5s | yes / no / 1.8s | yes / no / 1.2s | no / no / 1.6s |
| LangGraph | qwen2.5:1.5b | yes / yes / 3.3s | yes / yes / 1.3s | yes / no / 0.8s | yes / yes / 0.2s |
| OpenAIAgents | llama3.1:8b | yes / yes / 13.4s | yes / yes / 4.9s | yes / yes / 5.3s | no / no / 4.2s |
| OpenAIAgents | qwen3:4b-instruct | yes / yes / 10.3s | yes / yes / 1.9s | yes / yes / 3.4s | yes / yes / 0.3s |
| OpenAIAgents | qwen2.5:3b | yes / yes / 7.7s | yes / yes / 1.8s | yes / no / 2.5s | yes / yes / 0.2s |
| OpenAIAgents | llama3.2:3b | yes / yes / 7.0s | yes / no / 1.8s | yes / yes / 5.2s | no / no / 1.5s |
| OpenAIAgents | qwen2.5:1.5b | no / no / 28.1s | yes / yes / 1.4s | yes / no / 1.4s | yes / yes / 0.2s |
| PydanticAI | llama3.1:8b | yes / yes / 14.0s | yes / yes / 5.0s | yes / no / 2.3s | no / no / 4.1s |
| PydanticAI | qwen3:4b-instruct | yes / yes / 9.2s | yes / yes / 2.0s | yes / no / 1.5s | yes / yes / 0.3s |
| PydanticAI | qwen2.5:3b | yes / yes / 8.1s | yes / yes / 1.8s | yes / no / 1.1s | yes / yes / 0.2s |
| PydanticAI | llama3.2:3b | yes / yes / 7.0s | yes / no / 1.8s | yes / no / 1.0s | no / no / 1.5s |
| PydanticAI | qwen2.5:1.5b | yes / yes / 4.4s | yes / yes / 1.3s | yes / no / 0.8s | yes / yes / 0.2s |
| GoogleADK | llama3.1:8b | yes / no / 16.4s | yes / yes / 3.1s | yes / no / 2.3s | no / no / 4.1s |
| GoogleADK | qwen3:4b-instruct | yes / yes / 10.3s | yes / yes / 2.1s | yes / no / 1.5s | yes / yes / 0.3s |
| GoogleADK | qwen2.5:3b | yes / yes / 6.7s | yes / yes / 1.6s | yes / no / 1.2s | yes / yes / 0.3s |
| GoogleADK | llama3.2:3b | yes / yes / 7.5s | yes / yes / 2.1s | yes / no / 1.2s | no / no / 2.6s |
| GoogleADK | qwen2.5:1.5b | yes / yes / 4.7s | no / no / 0.6s | yes / no / 0.8s | yes / yes / 0.2s |

## Errors

- LangChain / llama3.1:8b / tool_error: RuntimeError: report service unavailable
- LangGraph / llama3.1:8b / tool_error: RuntimeError: report service unavailable
- PydanticAI / llama3.1:8b / tool_error: RuntimeError: report service unavailable
- GoogleADK / llama3.1:8b / tool_error: RuntimeError: report service unavailable
- LangChain / qwen3:4b-instruct / tool_error: RuntimeError: report service unavailable
- LangGraph / qwen3:4b-instruct / tool_error: RuntimeError: report service unavailable
- PydanticAI / qwen3:4b-instruct / tool_error: RuntimeError: report service unavailable
- GoogleADK / qwen3:4b-instruct / tool_error: RuntimeError: report service unavailable
- LangChain / qwen2.5:3b / tool_error: RuntimeError: report service unavailable
- LangGraph / qwen2.5:3b / tool_error: RuntimeError: report service unavailable
- PydanticAI / qwen2.5:3b / tool_error: RuntimeError: report service unavailable
- GoogleADK / qwen2.5:3b / tool_error: RuntimeError: report service unavailable
- LangChain / llama3.2:3b / tool_error: RuntimeError: report service unavailable
- LangGraph / llama3.2:3b / tool_error: RuntimeError: report service unavailable
- PydanticAI / llama3.2:3b / tool_error: RuntimeError: report service unavailable
- GoogleADK / llama3.2:3b / tool_error: RuntimeError: report service unavailable
- LangChain / qwen2.5:1.5b / tool_error: RuntimeError: report service unavailable
- LangGraph / qwen2.5:1.5b / tool_error: RuntimeError: report service unavailable
- PydanticAI / qwen2.5:1.5b / tool_error: RuntimeError: report service unavailable
- GoogleADK / qwen2.5:1.5b / tool_error: RuntimeError: report service unavailable

## Reading the table

- Best small model for tools: qwen3:4b-instruct (20/20 right tool, 16/20 correct answers, no
  needless call, 3.6 s mean). qwen2.5:3b is equal on tool choice (20/20, 15/20 answers) and faster
  (2.7 s). qwen2.5:1.5b is surprisingly usable (18/20, 13/20) but twice failed to emit a proper
  call (OpenAI Agents two_tools: no call at all; Google ADK wrong_tool: the call came back as text).
- llama3.1:8b and llama3.2:3b are the weakest: they call a tool for "capital of France"
  (no_tool: translate / lookup / weather) and llama3.2:3b picks a decoy for wrong_tool in 3 of 5
  frameworks. Size does not help: the 8B Llama is slowest (6.8 s) and loses to the 1.5B Qwen.
- tool_error measures the framework as much as the model: LangChain, LangGraph, PydanticAI and
  Google ADK let the tool's exception escape (marked "no"); only OpenAI Agents SDK turns it into a
  message for the model (so the model can report the failure: 3 of 5 models did).
- One run per cell at temperature 0; differences of a single cell are not significant.
