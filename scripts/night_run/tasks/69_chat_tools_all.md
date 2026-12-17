TODO "Open points": the browser-chat agent was driven by a real model (`qwen3:4b-instruct`) only for
keywords. Add live tests (skip without Ollama) where the model drives each other algorithm tool: translate,
zero-shot classify, analyze (spaCy/Morfeusz), ocr (a generated PNG), PII, documents. Assert on the tool call
log and the answer. Record per tool: called yes/no, correct yes/no, seconds.