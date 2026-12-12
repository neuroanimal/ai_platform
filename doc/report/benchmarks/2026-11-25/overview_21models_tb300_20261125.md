# 21 local models, time-budget protocol (300 s), 25-26 Nov 2026

Screening is a rule-based pre-assessment, not a verdict: 'correct' and 'incorrect' are candidates, 'manual review' needs a human. Latency is wall-clock time per request after a warm-up, on this machine.

- Protocol: same wall-clock budget per request for every model (300 s), max_tokens 16384 as a backstop only, loop detection after 10 repetitions, temperature 0, 2 runs per task, warm-up before measuring. Ollama on CPU, AMD Ryzen AI 7 PRO 350, 31 GB RAM, no GPU offload.
- Correct = candidate_correct* of the rule-based screening (version 4.8), not reviewed by a human for this run. Total = PL + EN out of 64.
- Timing caveat: the assistant's own test runs loaded the CPU during the gemma3:12b (23:04 to 23:29 UTC) and qwen3:4b-instruct (23:30 to 23:44 UTC) windows, so their seconds may be overstated; their scores are not affected.
- bielik-11b-v3.1 answers most English questions in Polish (24/32), which costs it the EN score; pllum-12b does it in 8/32. 'EN answers in Polish' is a heuristic (Polish letters or common Polish words in the answer).
- Agent-RAG: prompt v2, min_score 0.6 (bge-m3), top_k 3, max 5 steps. Rows for older models come from the 24 Nov v2 runs; bielik-4.5b fp16 was run in two variants only. pllum and bielik-11b-v3.1 do not call tools in the agent variants (retrieval 0/9), so they need the search_first_calc variant.

## Bilingual reasoning (16 tasks x 2 runs per language)

| Model | PL correct | EN correct | Total | PL median s | EN median s | p90 s | First token median s | Time limit stops | Loop stops | EN answers in Polish | Run window UTC |
|---|---|---|---|---|---|---|---|---|---|---|---|
| bielik-4.5b-v3:q8_0 | 28/32 | 30/32 | 58 | 24.7 | 19.4 | 53.6 | 0.7 | 0 | 0 | 0/32 | 2026-11-25T15:17 to 15:49 |
| bielik-minitron-7b-v3:q4_k_m | 28/32 | 28/32 | 56 | 23.0 | 11.2 | 26.7 | 0.7 | 0 | 0 | 0/32 | 2026-11-25T22:27 to 22:44 |
| bielik-11b-v2.6:q4_k_m | 26/32 | 28/32 | 54 | 61.3 | 24.8 | 115.1 | 1.2 | 2 | 0 | 0/32 | 2026-11-25T16:56 to 17:57 |
| llama3.1:8b | 26/32 | 26/32 | 52 | 4.5 | 9.3 | 20.9 | 0.5 | 0 | 0 | 2/32 | 2026-11-25T17:58 to 18:07 |
| phi4-mini | 26/32 | 26/32 | 52 | 5.9 | 4.6 | 11.2 | 0.3 | 0 | 0 | 0/32 | 2026-11-25T18:07 to 18:15 |
| pllum-8b-2512:q4_k_m | 24/32 | 28/32 | 52 | 3.3 | 2.0 | 20.2 | 0.5 | 0 | 0 | 0/32 | 2026-11-25T22:45 to 22:54 |
| gemma3:12b | 27/32 | 24/32 | 51 | 15.4 | 19.3 | 50.4 | 1.2 | 0 | 0 | 0/32 | 2026-11-25T23:04 to 23:29 |
| llama3.2:3b | 24/32 | 26/32 | 50 | 1.9 | 3.7 | 9.1 | 0.2 | 0 | 0 | 0/32 | 2026-11-25T14:38 to 14:43 |
| gemma3:4b | 24/32 | 26/32 | 50 | 5.7 | 8.8 | 20.5 | 0.4 | 0 | 0 | 0/32 | 2026-11-25T14:46 to 14:56 |
| pllum-12b-2512:q4_k_m | 28/32 | 22/32 | 50 | 3.9 | 3.5 | 23.5 | 0.6 | 0 | 2 | 8/32 | 2026-11-25T22:55 to 23:03 |
| qwen2.5:1.5b | 21/32 | 28/32 | 49 | 2.7 | 4.0 | 8.1 | 0.2 | 2 | 3 | 2/32 | 2026-11-25T14:12 to 14:26 |
| bielik-4.5b-v3:fp16 | 22/32 | 26/32 | 48 | 51.5 | 32.0 | 123.3 | 0.8 | 2 | 0 | 0/32 | 2026-11-25T15:50 to 16:54 |
| qwen3:4b | 26/32 | 22/32 | 48 | 71.6 | 67.2 | 247.4 | 0.5 | 3 | 0 | 0/32 | 2026-11-25T18:15 to 19:57 |
| qwen3:4b-instruct | 22/32 | 26/32 | 48 | 13.0 | 10.7 | 23.6 | 0.4 | 0 | 0 | 2/32 | 2026-11-25T23:30 to 23:44 |
| gemma3:1b | 20/32 | 26/32 | 46 | 1.7 | 2.3 | 6.1 | 0.1 | 0 | 0 | 0/32 | 2026-11-25T14:43 to 14:46 |
| phi3:mini | 20/32 | 26/32 | 46 | 6.9 | 5.9 | 52.6 | 0.4 | 0 | 6 | 2/32 | 2026-11-25T14:56 to 15:12 |
| qwen2.5:3b | 18/32 | 26/32 | 44 | 4.8 | 6.9 | 14.8 | 0.3 | 0 | 0 | 0/32 | 2026-11-25T14:26 to 14:34 |
| bielik-1.5b-v3:q4_k_m | 19/32 | 25/32 | 44 | 1.5 | 3.0 | 7.2 | 0.1 | 0 | 0 | 0/32 | 2026-11-25T15:13 to 15:16 |
| bielik-11b-v3.1:q4_k_m | 24/32 | 18/32 | 42 | 26.1 | 27.1 | 52.3 | 1.5 | 0 | 0 | 24/32 | 2026-11-25T21:56 to 22:26 |
| qwen2.5:0.5b | 7/32 | 26/32 | 33 | 0.3 | 1.1 | 3.6 | 0.1 | 0 | 3 | 0/32 | 2026-11-25T14:10 to 14:12 |
| llama3.2:1b | 14/32 | 18/32 | 32 | 1.3 | 1.8 | 6.1 | 0.1 | 0 | 0 | 0/32 | 2026-11-25T14:35 to 14:37 |

## Agent-RAG (11 tasks per variant)

| Model | rag | agent_search | agent_search_calc | search_first_calc | Best | rag mean s | Report |
|---|---|---|---|---|---|---|---|
| gemma3:4b | 10/11 | 7/11 | 8/11 | 10/11 | 10 (rag, search_first_calc) | 6.1 | agent_rag_v2_ollama_20261124.json (prompt v2) |
| bielik-4.5b-v3:fp16 | 10/11 |  |  | 5/11 | 10 (rag) | 30.3 | agent_rag_v2_bielik45_20261124.json (prompt v2) |
| bielik-minitron-7b-v3:q4_k_m | 10/11 | 8/11 | 9/11 | 10/11 | 10 (rag, search_first_calc) | 23.3 | agent_rag_v2_new_20261125.json (prompt v2) |
| gemma3:12b | 9/11 | 9/11 | 10/11 | 7/11 | 10 (agent_search_calc) | 16.6 | agent_rag_v2_new_20261125.json (prompt v2) |
| pllum-12b-2512:q4_k_m | 10/11 | 2/11 | 3/11 | 10/11 | 10 (rag, search_first_calc) | 12.4 | agent_rag_v2_new_20261125.json (prompt v2) |
| qwen3:4b-instruct | 9/11 | 5/11 | 7/11 | 10/11 | 10 (search_first_calc) | 6.0 | agent_rag_v2_new_20261125.json (prompt v2) |
| bielik-11b-v3.1:q4_k_m | 9/11 | 2/11 | 1/11 | 9/11 | 9 (rag, search_first_calc) | 36.3 | agent_rag_v2_new_20261125.json (prompt v2) |
| pllum-8b-2512:q4_k_m | 8/11 | 2/11 | 2/11 | 9/11 | 9 (search_first_calc) | 7.7 | agent_rag_v2_new_20261125.json (prompt v2) |
| llama3.2:3b | 8/11 | 6/11 | 7/11 | 8/11 | 8 (rag, search_first_calc) | 2.8 | agent_rag_v2_ollama_20261124.json (prompt v2) |
| qwen2.5:3b | 7/11 | 5/11 | 7/11 | 7/11 | 7 (rag, agent_search_calc, search_first_calc) | 2.9 | agent_rag_v2_ollama_20261124.json (prompt v2) |
| gemma3:1b | 5/11 | 4/11 | 2/11 | 5/11 | 5 (rag, search_first_calc) | 1.8 | agent_rag_v2_ollama_20261124.json (prompt v2) |
