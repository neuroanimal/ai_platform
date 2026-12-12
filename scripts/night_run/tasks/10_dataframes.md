G9: DataFrame and SQL engines.
- `code/common/engine/df/` has pandas, dask, pyspark, r, julia adapters. Read `base.py`.
  Polars is installed; install `duckdb`, `ibis-framework[duckdb]`, `dask[dataframe]`,
  `pyspark` (dry-run each; Java is available for Spark).
- Add `polars_adapter.py`, `duckdb_adapter.py`, `ibis_adapter.py`; verify dask and pyspark
  adapters live. One parametrised test running the same operations (load CSV, filter,
  group-by aggregate, join, to pandas) on every engine and comparing results.
