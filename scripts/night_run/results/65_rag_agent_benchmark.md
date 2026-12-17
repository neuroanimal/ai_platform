# 65_rag_agent_benchmark - result

- Status: **done**
- Start 03:02, end about 03:55 (2026-12-17). Local Ollama models only, nothing pulled or installed, no Docker, no paid API.

## Done
Reports (HTML, MD, JSON) in `doc/report/benchmarks/2026-12-17/`:

1. `rag_stacks.*` - retrieval over the stacks verified live (12 documents, 16 queries, top_k 5, Ollama bge-m3).
   Same figures as on 2026-12-13: native, Haystack, LangChain, DSPy Hit@1 0.938 / MRR 0.969; LlamaIndex 0.875 / 0.938;
   LightRAG 0.688 / 0.719 and 278 s to index (about 100x slower); native hashing 0.25 / 0.349.
2. `rag_stacks_txtai.*` - txtai and native with the cached MiniLM (0.938 / 0.969 both; index 20.8 s against 0.8 s).
   The first run also had these two stacks, with a short model name I invented (`MiniLM-multilingual`); they FAILED
   there (not a model id), which is my mistake and not a stack defect. Rerun with the full id, offline: PASS.
3. `agent_rag.*` - agent-RAG, 11 tasks, 4 variants, three models (right of 11):

| model | rag | agent_search | agent_search_calc | search_first_calc |
|---|---|---|---|---|
| bielik-minitron-7b-v3:q4_k_m | 10 | 6 | 8 | 10 |
| qwen3:4b-instruct | 9 | 6 | 7 | 10 |
| qwen2.5:3b | 7 | 3 | 7 | 8 |

   Letting the model decide to search (agent_search) is clearly worse than searching by code; qwen3:4b-instruct
   often answers "I don't have information" without calling the tool.
4. `agent_rag_orchestrator_auto.*` - orchestrator with `auto` routing: 10 of 11, facts found 9/9, 2.55 model calls,
   49 s per task (it routes steps to larger models, e.g. gemma3:12b).
   Caveat: `calc_minutes_en` answered "1440 minutes" yet is counted right by the rule-based screening (the expected 570
   appears later in the text); the screening is not a judge, so treat 10 as an upper bound.

## Model catalog (routing defaults), before and after the new reports
Catalog read before (reports without 2026-12-17) and after, with the same installed models:
- bielik-minitron-7b-v3: tools 0.82 -> 0.73, documents seconds 23.3 -> 16.5; qwen3:4b-instruct documents seconds 6.0 -> 4.0;
  qwen2.5:3b documents seconds 2.9 -> 3.0, tools seconds 6.2 -> 7.0 (quality values unchanged).
- Routing changes: `documents`, Polish question: pllum-12b -> **bielik-minitron-7b-v3**; `tools`, Polish arithmetic:
  bielik-minitron-7b-v3 -> **gemma3:12b**. Unchanged: documents/en gemma3:4b, tools/en gemma3:12b, chat/pl pllum-12b,
  chat/en bielik-4.5b:q8_0.
- Nothing to edit in code: the catalog reads the newest reports by itself. With 11 tasks one task is 0.09, so the
  tools flip is within noise.

## Skipped / notes
- No code changed, so no tests were run. Back-End venv and disk were not touched (no installs).
- `scripts/night_run/results/summary.md` was already modified before this task; not staged.

## Follow-ups
- Judge-based scoring for the agent-RAG calc tasks (screening false positive above).
- Re-run the tools variant of bielik-minitron to see whether 0.73 vs 0.82 is noise.
