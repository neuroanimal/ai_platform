# 08_rag_frameworks - result

- Status: **done** (adapters were recovered in commit 2e3d57f from an earlier interrupted run; this run added the benchmark report)
- Start 10:19, end about 10:35 (2026-12-13)

## Done
- haystack-ai 3.2.0, txtai 9.15.0, dspy 3.5.0, lightrag-hku 1.5.7 already installed in .venv.ai313 (nothing installed this run).
- Adapters Haystack, txtai, LlamaIndex, LangChain, DSPy, LightRAG exist and are live-verified (Ollama bge-m3); `test_rag_adapter_evaluator.py` + `test_rag_stacks_live.py`: 11 passed.
- Ran `rag_benchmark_cli adapters` (bilingual_retrieval, 12 docs, 16 queries, top_k 5), LightRAG LLM qwen2.5:3b.
  Reports: `doc/report/benchmarks/2026-12-13/rag_stacks.{json,html,md}` and `doc/report/benchmarks/2026-12-13/rag_stacks_txtai.{json,html,md}`.

| stack:embedder | Hit@1 | Hit@3 | MRR | Recall@5 | index s |
|---|---|---|---|---|---|
| native:hashing | 0.25 | 0.438 | 0.349 | 0.5 | 0.01 |
| native:ollama:bge-m3 | 0.938 | 1.0 | 0.969 | 1.0 | 4.0 |
| haystack:ollama:bge-m3 | 0.938 | 1.0 | 0.969 | 1.0 | 2.1 |
| llamaindex:ollama:bge-m3 | 0.875 | 1.0 | 0.938 | 1.0 | 3.0 |
| langchain:ollama:bge-m3 | 0.938 | 1.0 | 0.969 | 1.0 | 0.6 |
| dspy:ollama:bge-m3 | 0.938 | 1.0 | 0.969 | 1.0 | 1.6 |
| lightrag:ollama:bge-m3 | 0.688 | 0.75 | 0.719 | 0.75 | 224 |
| txtai:MiniLM-multilingual (own model) | 0.938 | 1.0 | 0.969 | 1.0 | 32.6 |
| native:st:MiniLM-multilingual | 0.938 | 1.0 | 0.969 | 1.0 | 1.0 |

Stacks with the same embedder are equal; the difference is only in indexing time. LightRAG (graph, LLM entity extraction)
is about 100x slower to index and worse on this small set (missed 4 of 16 queries, mostly en->en and pl->en).

## Skipped / notes
- `txtai:ollama:bge-m3` FAILS by design: txtai loads its own model by name and cannot call Ollama; rerun with the cached MiniLM (second report).
- Fixed one pylint line-too-long in adapter_evaluator.py docstring.
- Back-End venv check: `find ... -newer` showed `opentelemetry/util` newer than the 07 result; I installed nothing, so this is from another task running in parallel (09), not from this one. Worth a check.
- Untracked evidently_adapter.py / langfuse_adapter.py belong to task 09 and were not staged.
- No Docker containers used.

## Commit
e573af2 (report); results file committed next.
