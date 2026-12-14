In `/home/estagrz/repo/.venv.ai-free` (Python 3.13, no Back-End links or constraints):
- `smac` (SMAC3; if it needs Python <=3.10 put it in `.venv.ai39` instead and record why) and `tabpfn`
  (and its model weights: check size first; TabPFN v2 classifier/regressor checkpoint ~ tens of MB).
- `automl/automl.py`: backend `tabpfn` (small tabular data, n<=10k), and an `smac` hyper-parameter
  search in `supervised/model_selection.py` next to `optuna_search` (same interface).
- Prefect 3 (approved): install in this venv and move `PrefectFlowAdapter` to the Prefect 3 API, keeping
  Prefect 1.4 support in .venv.ai313 if the code can branch on the version cleanly; otherwise Prefect 3
  only and the test skips in .venv.ai313.
- BentoML 1.x here (blocked by Back-End pins in .venv.ai313): serve one ai_algorithms model
  (keywords or an sklearn classifier) as a Bento service locally, call it over HTTP, stop it.
- Tests run with this venv's python; skip elsewhere.