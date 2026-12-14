# 47_zero_shot_nli

Status: done. Start 12:49, end about 13:15, 2026-12-14.

## What was done
- `ZeroShotClassifier` (`text/zero_shot.py`): `method="nli"` default model is now
  `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7` (already cached, no download); the old small model is
  `DEFAULT_SMALL_NLI_MODEL`. The `embedding` method stays the default.
- `backend="onnx"` (int8) and `backend="onnx-fp32"` for NLI: export with `torch.onnx.export`, dynamic quantization with
  `onnxruntime`, cached under `~/.cache/aip_onnx` (1.4 GB after the benchmark: 338 MB int8 + 1.1 GB fp32).
- `method="llm"`: lettered options, one token, score = softmax of the option letters' log-probabilities (Ollama /v1
  returns them); without log-probabilities 1.0/0.0; multi-label = one yes/no question per label. Default adapter
  Ollama `qwen3:4b-instruct`; any initialized adapter via `llm=`.
- Benchmark `scripts/benchmarks/zero_shot_methods_benchmark.py`, report `doc/report/benchmarks/2026-12-14/zero_shot_methods.{html,md,json}`.

## Results (same 20 Polish sentences, 4 labels, 4 CPU threads)
| case | correct | s/sentence | size MB |
|---|---|---|---|
| embedding (default) | 20/20 | 0.007 | 471 |
| nli MiniLMv2 torch | 16/20 | 0.035 | 428 |
| nli mDeBERTa torch | 20/20 | 1.63 | 558 |
| nli mDeBERTa onnx int8 | 19/20 | 0.10 | 338 |
| nli mDeBERTa onnx fp32 | 20/20 | 0.15 | 1116 |
| llm qwen3:4b-instruct | 20/20 | 0.18 to 0.9 | - |

## Decisions and deviations
- **optimum not used**: the Back-End pins optimum 2.3.0, which has no `optimum.onnxruntime`; `optimum-onnx` needs
  optimum 2.1 (pip dry-run: ResolutionImpossible). I did not override the pin; used torch export + onnxruntime instead.
  No package was installed; Back-End venv untouched.
- The Hub weights are float16: the first export failed to load in onnxruntime (float16 scale) until the model was
  loaded as float32.
- **int8 loses accuracy** (19/20, mean top score 0.41 against 0.95); three other quantization variants were worse
  (15 to 18/20). So I added the `onnx-fp32` backend: torch-identical scores (1e-5), 10x faster than torch. Recommend it
  over int8 for mDeBERTa.
- LLM scores are saturated (about 1.0), so they rank but do not express confidence. The set is easy (embedding 20/20 too).
- Docker not used, no paid API, no downloads (network). /mnt/c was 150 GB free at start (about 1.4 GB added).

## Tests
`test/functional/integration_test/test_zero_shot_methods.py` (5 tests: validation, fake LLM with and without
log-probabilities, ONNX int8 and fp32 on 3 sentences, live Ollama; the last two skip when the model or server is missing)
plus the existing zero-shot and Polish NLI tests: 13 passed. Architecture rule test: 2 passed. Pylint 10.00 on the benchmark;
zero_shot.py and the test only have the known `no-name-in-module` (package not resolvable from the repo root).

## Follow-ups
In TODO.md item 0: static quantization with calibration, harder test set.

Commit: see git log (feat(zero-shot) ...).
