# 53_readme_scenarios

- Status: done
- Start 2026-12-14 21:52, end 22:09 (CET)
- Commit of the work: b3be970

## What was done
- New README section "Example scenarios" (after "Environments"): contents list, 34 scenarios in 7 groups
  plus the access points (CLI, REST, MCP, Streamlit), then the existing details sections
  (renamed "What exists (details)"). A pointer to it was added to the intro.
- Every scenario was run in `.venv.ai313` before it was written; the README shows the code verbatim and
  the output it printed. All 35 scripts exit 0 and a second pass gave identical output (except `supervised`, see below).
- Sources: `scripts/readme_scenarios/*.py` (self-contained, copyable to a Pages demo) and `run_all.sh <python>`.
- Test: `test/functional/integration_test/test_readme_scenarios.py` runs the 12 scenarios that need no model or server
  (12 passed, pylint 10.00).
- Offline runs: `HF_HUB_OFFLINE=1`, so nothing was downloaded; no packages installed; no paid API called;
  no Docker used. Back-End venv untouched (no install was done, so no marker check was needed).

## Defects found while running the scenarios
- FIXED: `TimeSeriesForecasting.arima` and `.sarima` crashed on numpy input (`conf_int.values` on an ndarray).
  Now `np.asarray(conf_int)`, which also still works for pandas input. One-line change in
  `time_series/time_series_forecasting.py`.
- `cross_validate_model` and `grid_search` use `random_state=None` by default, so the scores in the first
  draft changed between runs (0.92, 0.93, 0.95). The scenario now passes `random_state=0` (output 0.94 / 0.95, stable).
  Defaults not changed.

## Decisions / skipped
- LaTeX: the compile step does not run here (TinyTeX lacks `standalone.cls`; the repo's own `latex_example`
  fails the same way). Installing it would need a download, so the scenario only shows `render` and the README says
  the compile step was not run.
- Diffusion (images): uses the cached tiny test pipeline (noise picture); the default `sd-turbo` is not cached and
  was not downloaded. HTR: typed text, so the scenario shows only the result type, not the text.
- Streamlit: only started headless and `/_stcore/health` answered `ok`; pages not clicked through.
- The MCP and REST checks started their own processes (REST PID stopped by PID); nothing left running.
- Model sizes in the README are the sizes in the local HF cache (458 MB MiniLM, 593 MB pl-en, 90 MB resnet18,
  1.2 GB CLIP, 471 MB TrOCR); the sd-turbo size was not verified, the README says "several GB, check first".
- README scenarios are not generated at build time: the README embeds the scripts by copy, so after editing a script
  the README block must be updated by hand (or regenerate with a similar one-off script).
- Scenario scripts are doc snippets (several statements per line); they are not linted with Pylint, only the test file is.

## Follow-ups
- Decide whether `cross_validate_model` / `grid_search` should default to a fixed `random_state`.
- Install the `standalone` class (tlmgr) when a download is allowed, then add a compiled LaTeX scenario.
- `scripts/night_run/results/summary.md` was already modified before this task and was not staged.
