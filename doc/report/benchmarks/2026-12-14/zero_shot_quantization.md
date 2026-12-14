# Zero-shot NLI: quantization variants of mDeBERTa (ONNX)

| variant | correct | mean top score | s/sentence | MB |
|---|---|---|---|---|
| fp32 (reference) | 20/20 | 0.954 | 0.376 | 1116 |
| dynamic per-channel | 18/20 | 0.402 | 0.18 | 339 |
| dynamic MatMul only | 15/20 | 0.388 | 0.118 | 917 |
| dynamic MatMul only, per-channel | 18/20 | 0.423 | 0.149 | 917 |
| static QDQ per-channel MatMul, minmax | 11/20 | 0.285 | 0.79 | 862 |
| static QDQ per-channel MatMul, percentile | 7/20 | 0.287 | 0.648 | 862 |
