from ai_platform.common.llm.ollama_adapter import OllamaAdapter
from ai_platform.common.framework.langchain_adapter import LangChainAdapter

llm = OllamaAdapter(); llm.initialize({"model": "qwen2.5:1.5b", "max_tokens": 16, "temperature": 0})
agent = LangChainAdapter()          # also: langgraph, crewai, autogen, haystack, ...
agent.initialize({"prompt": "Answer in one word: {q}", "llm": llm})
print(agent.execute({"input": "capital of Poland?"})["output"])
