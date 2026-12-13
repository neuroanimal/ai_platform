# 18_data_engineering

- Status: done (with decisions below)
- Start 20:44, end 20:49 (2026-12-13)
- Commit: 586c15d (feat), result file in the following chore commit

## Done
- `code/common/engine/pipeline/flow_adapter.py`: `PrefectFlowAdapter.run(steps, initial, max_retries)`
  chains named callables as Prefect tasks and runs `flow.run()` in process (no server, no cloud). A failing
  step is reported in `states`, not raised.
- `code/common/engine/pipeline/data_quality.py`: `DataQualityChecker` with `Expectation` kinds not_null,
  unique, range, regex; `check()` returns a dict, `to_html()` an escaped HTML table. Pure pandas.
- `ai_algorithms/text/web.py`: `fetch_text(url, timeout)` (requests, User-Agent, http/https only),
  `extract_text(html)` (trafilatura: text, title, date); exported from `text/__init__.py`.
- Tests: `test/.../common/test_pipeline_engine.py`, `test/.../backend/test_text_web.py`: 8 passed
  (offline); architecture rule test passed. Pylint of source files 10.00; the two test files only show
  import-error for `ai_platform.*` (package alias not known to pylint here, same as other tests).

## Decisions
- Prefect 3.x is impossible under `be_constraints.txt` (fastapi, click pins) - dry-run proven. Prefect 1.4.1
  installed instead; it runs flows locally on Python 3.13 (verified). It is a legacy line; see TODO.md.
- soda-core: `ResolutionImpossible`, skipped. great-expectations 1.25.0 installs cleanly and is installed,
  but the adapter does not use it (a pure pandas checker is deterministic and has no context/datasource
  boilerplate). Follow-up: optional GX backend.
- Skipped on purpose (platforms): Airflow, Dagster, dbt, Airbyte.

## Packages installed
prefect 1.4.1, great-expectations 1.25.0, trafilatura 1.12.2 (+ courlan, htmldate, justext, dateparser,
distributed, pendulum, croniter, toml, tblib, zict, python-slugify, text-unidecode,
marshmallow-oneofschema). Back-End venv check (`find -newer marker`): nothing changed.

## Follow-ups
- Prefect 3 adapter in a free venv; optional great-expectations backend; live `fetch_text` was not run
  (no network test, by design).
