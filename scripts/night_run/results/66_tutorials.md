# 66_tutorials

- Status: done
- Start 2026-12-17 03:47, end 04:01 (CET)
- Commit: 825364d (`feat(doc): four runnable tutorials and a runner; fix SHAP 3-D output`)

## Done
- `scripts/run_tutorial.py`: runs the ```python blocks of a Markdown file in one namespace and writes the real
  output in a ```text block under each; a failing block leaves the file unchanged (Pylint 10.00/10).
- `doc/tutorials/01_tabular_classification.md` (split, CV, grid, Optuna, AutoML sklearn leaderboard, SHAP; 5 s).
- `doc/tutorials/02_polish_text_pipeline.md` (HTML to Markdown, PII with PESEL/NIP/phone, YAKE, zero-shot, spaCy, Morfeusz; 19 s).
- `doc/tutorials/03_rag_local_model.md` (bge-m3 + qwen2.5:3b, retrieval metrics, RAGAS and DeepEval with gemma3:4b judge,
  unanswerable question; 501 s, mostly the judges). All run through the runner, outputs are the real ones.
- `doc/tutorials/04_knowledge.md` (graph, SPARQL incl. path and aggregate, HermiT reasoning, inconsistency, SHACL fail then pass; 4 s).
- README: section "Tutorials" with the four links (before "What exists (details)").

## Fix found by running the tutorials
- `ExplainableAI.shap_explanation` returned 60 importances for 30 features with the current SHAP, which returns one
  3-D array (samples, features, classes) instead of a list. Now the first class is taken, as for the list form.
  Test: `test/basic-structural/static/basic_unit_test/backend/test_shap_explanation_shape.py` (passes; 28 passed with the
  neighbouring extensions test).

## Notes
- Judge scores in tutorial 3 are from a 4B judge: RAGAS faithfulness 1.0 vs DeepEval 0.57 on the same answers, and
  answer_correctness 0.56-0.89 for correct short answers. The tutorial says so and tells the reader to compare only
  configurations with the same judge. Numbers will differ on re-run; the runner rewrites them.
- Pylint on the new test reports import-error for `ai_platform` (environment of pylint, not of pytest); the same
  for neighbouring tests, not changed.
- Nothing installed, no downloads (models were already cached/pulled), no Docker, no paid API, Back-End venv untouched.

## Follow-ups
- Re-run `scripts/run_tutorial.py` on each tutorial when an API they use changes (a failing block stops the run).
- Optionally add a test that runs tutorials 1, 2 and 4 (fast ones) in CI.
