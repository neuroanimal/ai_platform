# 20_dl_frameworks_devtools

- Status: done
- Start 2026-12-13 20:55, end about 21:10
- Commits: see `git log` (feat commit, then this result commit)

## Done
- `deep_learning/cnn.py`: new `trainer="torch"` (default, plain loop unchanged) or `"lightning"` (same network in a
  LightningModule, CPU Trainer, `enable_progress_bar=False`, no logger, no checkpoints; `loss_history_` filled from
  the epoch loss). Unknown value raises ValueError; `trainer` is in `get_params`. lightning 2.6.6 was already present.
- Tests in `test_ai_algorithms_extensions.py`: both trainers > 0.95 on digits (15 epochs), unknown trainer. 4 CNN tests passed.
- fastai: dry-run clean (no conflict), installed. New `deep_learning/fastai_tabular.py` `FastaiTabularClassifier`
  (sklearn interface, continuous columns, CPU); test on wine > 0.9 passed. Pylint 10.00/10 for both files
  (the directory-wide 9.90 is a pre-existing duplicate-code between cnn.py and rnn.py).
- Dev tools dry-run: ty, pyrefly, black no conflicts, installed; ruff was already linked from the Back-End venv.
  `bin/ruff` did not exist in this venv, so I added a symlink `.venv.ai313/bin/ruff` -> Back-End `bin/ruff` (read only use).
- Makefile targets `lint-ruff`, `typecheck-ty`, `typecheck-pyrefly` (ai_algorithms only, `VENV` overridable).
  Findings, not fixed: ruff 21 (17 F401, 4 E722, 7 auto-fixable), ty 33, pyrefly 1 (preset basic).
  `make lint-ruff` exits 1 because of those findings.

## Installed (.venv.ai313)
ty 1.4.0, pyrefly 1.5.3, black 26.12.0, fastai 2.8.12 (+ fastcore, fastdownload, fastprogress, fasttransform,
plum-dispatch, python-fasthtml, pytokens). `find -newer` on the Back-End venv printed nothing.

## Skipped
- black is installed but has no Makefile target (not requested). Findings not fixed, as instructed.

## Follow-ups
- TODO.md "Next": fix the ruff / ty / pyrefly findings.
