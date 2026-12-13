# 13_automl - result

- Status: done (finished interactively on 2026-12-13 12:45-12:55; the night-run session
  was killed at 11:25 after 32 min, see below)
- Module: `code/backend/service_layer/ai_algorithms/automl/automl.py` -
  `AutoML(backend).fit(X, y, task, time_budget_s)` returns a leaderboard and the best
  model with `predict`; backends `flaml` (FLAML 2.8.0), `mljar` (mljar-supervised 1.4.0),
  `h2o` (h2o 3.46.0.12, Java), `sklearn` (built-in fallback), `auto` = first installed.
- Not installed (constraint conflicts with the Back-End's scikit-learn 1.8 pins):
  `autogluon.tabular`, `pycaret`, `auto-sklearn`. They need a separate venv.
- Tests: `test/basic-structural/static/basic_unit_test/backend/test_automl.py`, 7 passed
  with `-n 4` in 110 s. Pylint 10.00/10.

## Why the night-run session died
H2O hung inside a parallel (xdist) pytest worker. While cleaning up, the agent ran
`ps aux | grep -E "[p]ytest|[h]2o.jar" | awk '{print $2}' | xargs -r kill`; the kiro-cli
process carries the whole prompt (which mentions pytest) on its command line, so it
killed itself (exit 143). Standalone, H2O AutoML on iris takes about 50 s and its JVM
exits after `shutdown()`.

Fixes: the H2O test now runs in its own subprocess with a 180 s limit; the night-run
preamble forbids killing by pattern and running servers/JVMs inside xdist workers.
