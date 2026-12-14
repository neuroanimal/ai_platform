TODO "LLM, agents, RAG": harder local tool-calling tests (Ollama only, models already pulled:
`llama3.1:8b`, `qwen3:4b-instruct`, `qwen2.5:3b`, `qwen2.5:1.5b`, `llama3.2:3b`; pull nothing).
Cases: two tools in one question, a wrong tool offered next to the right one, a tool that raises,
no tool needed. For LangChain, LangGraph, OpenAI Agents SDK, PydanticAI (ADK if quick). Assert on the
tool call log. Result: an HTML+MD table framework x model x case (called right tool, correct answer,
seconds) under `doc/report/benchmarks/<date>/`; summarise the best small model for tools.