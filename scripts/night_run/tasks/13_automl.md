G11: AutoML.
- Dry-run `flaml`, `autogluon.tabular`, `h2o`, `pycaret`, `auto-sklearn`, `mljar-supervised`.
  Install those that fit the constraints; record each conflict (expected for pycaret and
  auto-sklearn because of scikit-learn 1.8). Do NOT create another venv tonight; record
  which packages would need one.
- `ai_algorithms/automl/automl.py`: one interface `AutoML(backend).fit(X, y, task,
  time_budget_s)` returning a leaderboard (model, score, fit time) and the best model with
  `predict`; backends for whatever installed. Tests with small sklearn datasets and a
  30-60 s budget each.
