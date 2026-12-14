# Zero-shot methods, 20 Polish sentences, 4 labels

| case | correct/20 | accuracy | s per sentence | load s (first use) | size MB | mean top score | wrong |
|---|---|---|---|---|---|---|---|
| embedding (default) | 20/20 | 100% | 0.007 | 8.0 | 471 | 0.956 | - |
| nli small MiniLMv2, torch | 16/20 | 80% | 0.035 | 1.9 | 428 | 0.762 | ekonomia->polityka; ekonomia->sport; technologia->polityka; technologia->polityka |
| nli mDeBERTa, torch | 20/20 | 100% | 1.627 | 1.9 | 558 | 0.954 | - |
| nli mDeBERTa, onnx int8 | 19/20 | 95% | 0.104 | 17.1 | 338 | 0.413 | polityka->ekonomia |
| nli mDeBERTa, onnx fp32 | 20/20 | 100% | 0.151 | 11.2 | 1116 | 0.954 | - |
| llm qwen3:4b-instruct (Ollama) | 20/20 | 100% | 0.915 | 0.0 | 0 | 1.0 | - |
