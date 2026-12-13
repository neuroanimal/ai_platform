G10: data engineering, the useful subset.
- Install `prefect`, `great-expectations` or `soda-core` (whichever installs cleanly; dry-run
  each), `trafilatura` (web text extraction).
- `code/common/engine/pipeline/`: a small orchestration adapter for Prefect (run a flow of
  ai_platform steps locally, ephemeral server, no cloud) and a data-quality adapter
  (expectations on a DataFrame: not null, unique, range, regex; report as dict + HTML).
- `ai_algorithms/text/web.py`: `fetch_text(url)` with trafilatura (main text, title, date),
  with a timeout and a User-Agent; offline unit test on a saved HTML string.
- Skip Airflow, Dagster, dbt, Airbyte (platforms) - record that in the result file.
