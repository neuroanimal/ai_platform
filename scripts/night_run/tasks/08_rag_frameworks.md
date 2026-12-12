G5: RAG frameworks.
- Existing adapters in `code/common/rag/` (haystack, txtai, llamaindex, langchain,
  ragflow, verba, native, ...). Install `haystack-ai`, `txtai`, `dspy`, `lightrag-hku`
  (dry-run each; GraphRAG only if it installs cleanly).
- Verify haystack, txtai, llamaindex, langchain adapters live (Ollama, embeddings
  `nomic-embed-text` or `bge-m3` via Ollama if present, else sentence-transformers
  multilingual MiniLM from the HF cache). Add DSPy and LightRAG adapters.
- Run the existing retrieval benchmark CLI (`rag_benchmark_cli`) or agent-RAG benchmark
  with the adapters that work, in the background with a log; write the HTML+MD report
  under `doc/report/benchmarks/<date>/` and summarise it in your result file.
