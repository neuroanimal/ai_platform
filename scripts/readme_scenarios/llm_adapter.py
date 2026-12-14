from ai_platform.common.llm.ollama_adapter import OllamaAdapter

llm = OllamaAdapter()
llm.initialize({"model": "qwen2.5:0.5b", "max_tokens": 16, "temperature": 0})   # local Ollama
print(repr(llm.generate("Say hello in one word.")))
llm.shutdown()
