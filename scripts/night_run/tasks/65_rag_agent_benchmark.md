Benchmarks with local models only (Ollama, models already pulled; pull nothing):
the retrieval benchmark over every RAG stack verified live so far, and the agent-RAG benchmark with
`qwen3:4b-instruct`, `qwen2.5:3b`, `bielik-minitron-7b-v3:q4_k_m`, plus the orchestrator variant with
`auto` routing. Run in the background with logs; HTML+MD reports under doc/report/benchmarks/<date>/;
refresh the model catalog's view (routing defaults) and record changes in the result file.