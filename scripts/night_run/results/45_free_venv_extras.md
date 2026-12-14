# 45_free_venv_extras

Status: done. Start 12:26, end about 12:50 (2026-12-14).

## Done
- Installed in `~/repo/.venv.ai-free`: smac 2.4.1 (Python 3.13 works, so `.venv.ai39` not needed), prefect 3.9.8,
  bentoml 1.4.40, tabpfn 10.3.0 with CPU torch 2.15.0+cpu (209 MB from the PyTorch CPU index; the default
  wheel was 539 MB plus CUDA libs, so the CPU index was chosen).
- TabPFN v2 weights (ungated; sizes checked by HEAD first): classifier 29 MB, regressor 44 MB, in `~/.cache/tabpfn` (71 MB).
  v2.5+ are gated (browser licence), not used.
- `automl.py`: backend `tabpfn` (n <= 10000, else ValueError), classification and regression.
- `supervised/model_selection.py`: `smac_search`, same interface/result as `optuna_search`, exported.
- `flow_adapter.py`: branches on Prefect major version (>=2 functional API, 1.x old code); 5 tests pass in
  .venv.ai-free (Prefect 3) and in .venv.ai313 (Prefect 1.4.1).
- BentoML: `code/backend/ui_layer/bento/classifier_service.py` (SVM from ai_algorithms), served on 127.0.0.1,
  called over HTTP, stopped; automated in a test.
- 3 new tests in `test_free_venv_live.py` (tabpfn, smac, bentoml): pass in .venv.ai-free; skip in .venv.ai313.
  Pylint 10.00 on changed files except bento (import-error disabled inline).
- VERIFIED rows, PYTHON_VERSIONS.md and TODO.md updated.

## Notes
- `pip check` in .venv.ai-free: langroid wants redis<6, Prefect brought redis 8.2.0; textual/rich mismatch and
  missing check-jsonschema were pre-existing/unrelated. Not fixed.
- Back-End venv untouched (never used its python; no mtime changes in the last 20 minutes).
- Downloads over 100 MB: torch CPU 209 MB. C: free 152 -> 150 GB.
- Prefect 3 used PREFECT_HOME=/tmp/prefect_home in tests (ephemeral local API, no server left running).
- No Docker used.

## Follow-ups
- ty/pyrefly on the new code; Bento build/containerize not tried.

Commit: 6a5ccca
