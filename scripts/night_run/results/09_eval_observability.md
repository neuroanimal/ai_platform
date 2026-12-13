# 09_eval_observability - result

- Status: **done** (Langfuse tested with a fake only, as instructed)
- Start 10:28, end about 10:50 (2026-12-13)

## Done
- Reviewed and finished the uncommitted `langfuse_adapter.py` and `evidently_adapter.py` (only a line wrap needed; both Pylint 10.00/10).
- Evidently: real run, two DataFrames (shifted numeric column, same categorical) gives K-S drift on `x`, none on `c`, HTML report written (3.7 MB).
- DeepEval 4.3.7 live with `OllamaModel(gemma3:4b)`, AnswerRelevancy on 3 questions: scores 1.0, 1.0, 0.0 (off-topic answer lowest).
- RAGAS 0.4.4 live with `ChatOllama(gemma3:4b)` + `OllamaEmbeddings(bge-m3)`, AspectCritic and ResponseRelevancy: 1.0/1.0/0.0 and 1.0/0.94/0.0. Took about 1 minute.
- Langfuse: fake-client test of trace, spans, scores, flush, URL failure; plus a check that the real SDK 5.3.0 has every method used.
- MLflow: logged a run of `SupervisedLearning().svm` (sqlite store and artifacts in pytest tmp dir under /tmp), read it back (param and `train_score`).
- Tests: `test_evaluation_observability.py` (6 passed) and `test/functional/integration_test/test_eval_live.py` (2 passed live), existing `test_evaluation_adapters.py` still passes.

- Commit: 0e30d19

## Packages
- None installed: deepeval 4.3.7, ragas 0.4.4, langfuse 5.3.0, mlflow 3.18.0, evidently 0.7.23 were already in `.venv.ai313`. The `pip install --dry-run` for deepeval and ragas wanted to DOWNGRADE to 0.10.7 / 0.0.22 (resolver quirk), so I did not install. The Back-End venv `find -newer` check printed nothing.

## Skipped / notes
- No Docker, no Langfuse server (as instructed). `test_eval_live.py` asserts only ordering (correct answers beat off-topic), since a 4B judge is noisy.
- Pylint on test files reports import-error for `ai_platform.*` (same as the existing tests; package alias not visible to pylint); no other messages in the new adapters.
- The new adapters are not registered in a registry (the registry is empty by design; users register).

## Follow-ups
- Run the Langfuse adapter against a real server later (see TODO 0d).
