# Coverage of ai_algorithms, night run 62_coverage (2026-12-17)

Measured with `pytest --cov=ai_platform.backend.service_layer.ai_algorithms -n 8 test/basic-structural/` (line coverage, statements). Before: 355 s, after: 215 s run. The 10 least-covered modules with at least 15 statements were chosen.

| Module | Statements | Before % | After % | Change (points) | Lines still missed |
|---|---:|---:|---:|---:|---:|
| text/polyglot_nlp | 61 | 0.0 | 98.4 | +98.4 | 1 |
| text/allennlp_wrapper | 68 | 0.0 | 36.8 | +36.8 | 43 |
| deep_learning/transfer_learning | 97 | 15.5 | 100.0 | +84.5 | 0 |
| deep_learning/fine_tuning | 74 | 16.2 | 100.0 | +83.8 | 0 |
| text/zero_shot | 175 | 20.0 | 79.4 | +59.4 | 36 |
| text/few_shot | 64 | 20.3 | 76.6 | +56.2 | 15 |
| computer_vision/computer_vision | 157 | 25.5 | 86.6 | +61.1 | 21 |
| time_series/time_series_forecasting | 98 | 25.5 | 95.9 | +70.4 | 4 |
| ocr/ocr | 105 | 27.6 | 100.0 | +72.4 | 0 |
| anomaly_detection/anomaly_detection | 126 | 27.8 | 96.0 | +68.3 | 5 |

Whole package: 68.2% (3136/4596) before, 83.4% (3832/4596) after.

Not covered on purpose: model downloads (SentenceTransformer, NLI pipeline, ONNX export, TrOCR weights, SetFit training, allennlp training), real Tesseract/EasyOCR/PaddleOCR runs and TensorFlow training; those stay with the live tests in `test/functional/integration_test/`.

New test files: `test/basic-structural/static/basic_unit_test/backend/test_coverage_text_models.py`, `test_coverage_vision_models.py`, `test_coverage_series_anomaly.py`.
