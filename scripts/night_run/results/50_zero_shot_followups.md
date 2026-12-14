# 50_zero_shot_followups

Status: done. Start 21:13, end about 21:35, 2026-12-14.

## What was done
- ONNX fp32 is now documented as the recommended NLI backend in `zero_shot.py` (20/20, 0.15 s/sentence vs torch
  1.63 s); int8 documented as fast, small, slightly less accurate (19/20, flat scores).
- New `scripts/benchmarks/zero_shot_quant_benchmark.py`: quantizes the cached fp32 export in several ways
  (work dir /tmp/aip50, removed afterwards) and scores them on the 20-sentence Polish set.
  Report: `doc/report/benchmarks/2026-12-14/zero_shot_quantization.{md,json}`.

## Results (20 sentences, mean top score, fp32 = 0.954)
| variant | correct | mean top |
|---|---|---|
| fp32 | 20/20 | 0.954 |
| dynamic int8 (night 47) | 19/20 | 0.41 |
| dynamic per-channel | 18/20 | 0.40 |
| dynamic MatMul only | 15/20 | 0.39 |
| dynamic MatMul only, per-channel | 18/20 | 0.42 |
| static QDQ per-channel, MinMax, 12 calibration sentences | 11/20 | 0.29 |
| static QDQ per-channel, Percentile | 7/20 | 0.29 |

Conclusion: no quantization tried beats the default int8; keep it as the "small and fast" option.

## Decisions / skipped
- First run had a calibration mismatch (Polish hypothesis, test used English template) and Percentile failed on
  ragged shapes; fixed (same template, padded to 48) and re-ran; the table above is the second run.
- Not tried: quantizing only selected layers (attention and head in fp32); left in TODO.md.
- No downloads, no packages installed, Back-End venv untouched (no pip use). Disk added: about 3 MB.
- Tests: `test_zero_shot_methods.py` 5 passed. Pylint 10.00 on the new script.

## Follow-ups
TODO.md item 0: harder test set, selective-layer quantization, optimum-onnx.
