TODO follow-up (06): tool-calling agents live.
- Ollama models with tool support present: `llama3.1:8b`, `qwen3:4b-instruct`, `qwen2.5:3b`.
- Add a tool-calling test (a calculator tool and a lookup tool) to `test_framework_adapters_live.py`
  for LangChain, LangGraph, OpenAI Agents SDK, Google ADK and PydanticAI; CrewAI and langchain-openai in
  the free venv. The agent must actually call the tool (assert on the tool's call log), not just answer.
- Record per framework x model: tool called yes/no, correct answer yes/no, seconds - table in the result.
