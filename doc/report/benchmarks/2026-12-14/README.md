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
