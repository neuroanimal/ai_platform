# 10_dataframes - result

Status: done. Start 10:36, end about 10:50 (2026-12-13). Commit: 122508b

## Done
- New adapters in code/common/engine/df/: polars_adapter.py (PolarsDataFrame), duckdb_adapter.py (DuckDBDataFrame), ibis_adapter.py (IbisDataFrame, DuckDB backend). Pylint 10.00/10.
- base.py: added non-abstract group_agg, join, to_pandas (raise NotImplementedError), so r and julia adapters stay valid. Same three methods added to the pandas, dask and pyspark adapters (add-only).
- pyspark_adapter.normalize fixed: Spark's DataFrame.columns is read-only, so the old assignment would raise; it now uses toDF.
- test/functional/integration_test/test_df_engines.py: one parametrised test, same operations on pandas (reference), polars, dask, duckdb, ibis, pyspark: load CSV with padded headers, normalize, filter "amount > 10", group-by sum, join, to pandas, compared with assert_frame_equal. Plus a save round trip per engine (11 passed, 1 skipped: Spark writes a directory, so it is skipped by design). dask and pyspark ran live (Java 21, local[2]).
- Filter conditions are SQL-style strings valid on all engines; ibis also takes deferred or callable expressions.

## Packages installed (.venv.ai313)
duckdb 1.5.6, ibis-framework 12.0.0 (+ atpublic, parsy, sqlglot, pyarrow-hotfix), dask 2026.11.0 (+ locket, partd), pyspark 4.3.0 (+ py4j). All dry-run first. After each install the Back-End venv check printed nothing.

## Decisions and problems
- duckdb 2.0.1 was installed first; ibis 12.0.0 con.sql() fails with it (fetch_arrow_table removed), so I downgraded to duckdb<2 (1.5.6). The duckdb adapter itself passed on 2.0.1 too. Open: pin duckdb<2 when ibis is used.
- Warning only: PySpark 4.3 says it does not fully support pandas 3 (toPandas worked in the test).
- Not changed (existing, out of scope): _require_df in the pandas, dask and pyspark adapters returns None; pyspark head/describe return None (they call show()); pyspark save writes a directory.
- No Docker used. Nothing pushed. The R and Julia adapters were not touched or tested.

## Follow-ups
- Decide whether to fix the existing head/describe return values and _require_df.
- Add the new engines to the README of code/common/engine/df.
