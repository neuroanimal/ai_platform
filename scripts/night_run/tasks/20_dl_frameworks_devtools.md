G12 + G19.
- Install `lightning` is present; add a `LightningTrainer` option to `deep_learning/cnn.py`
  (`trainer="lightning"`: same model as a LightningModule, CPU, `enable_progress_bar=False`),
  keeping the plain torch loop as default; test that both reach >0.95 on digits.
- fastai: dry-run; integrate a tabular learner wrapper only if it installs without conflicts.
- Dev tooling: dry-run `ty`, `pyrefly`, `ruff`, `black`. Add Makefile targets `lint-ruff`,
  `typecheck-ty`, `typecheck-pyrefly` that run on `code/backend/service_layer/ai_algorithms/`
  only, and record the number of findings of each (do not fix the findings tonight).
