# Polish NLI zero-shot, 2026-12-14

Script: `scripts/benchmarks/polish_nli_benchmark.py`. 20 hand-written Polish sentences,
4 labels (sport, polityka, ekonomia, technologia), CPU, 4 threads. Tables:
`polish_nli_benchmark.html`, `polish_nli_benchmark.md`, raw `polish_nli_benchmark.json`.

| model | correct/20 | classify s | size MB |
|---|---|---|---|
| MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli (default) | 16 | 0.7 | 428 |
| MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7 | 20 | 25 | 558 |
| joeddav/xlm-roberta-large-xnli | not run (2244 MB, over the download budget) | | |

Recommendation: mDeBERTa-v3-base when accuracy matters, the default MiniLM for speed.
The English and the Polish hypothesis template gave the same result. A 20-sentence set is
small: the difference is 4 sentences, not a general ranking.

## Zero-shot methods (task 47)

`zero_shot_methods.{html,md,json}`: embedding, NLI (small and mDeBERTa, torch), NLI mDeBERTa
as ONNX int8 and fp32, and the LLM method (Ollama `qwen3:4b-instruct`), on the same 20 Polish
sentences and 4 labels (`scripts/benchmarks/zero_shot_methods_benchmark.py`, 4 CPU threads).

- ONNX int8 (dynamic quantization of the exported model) is 15 times faster than torch but loses
  one sentence (19/20) and its scores are much flatter (mean top score 0.41 against 0.95). Two
  other quantization variants (MatMul only, per channel, reduced range) were worse (15 to 18/20).
- ONNX fp32 gives the torch scores (differences about 1e-5) and is 10 times faster than torch on this CPU,
  so it is the better ONNX choice for mDeBERTa; its file is 1.1 GB.
- The LLM method is exact on this set; its scores are saturated (the model puts almost all
  probability on one letter), so they rank but do not say how sure it is. Seconds per sentence
  depend on whether Ollama has the model loaded (0.18 to 0.9 s in four runs).
- The 20 sentences are an easy set: embedding also scores 20/20. Do not read the table as a ranking.
