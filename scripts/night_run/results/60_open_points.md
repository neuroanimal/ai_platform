# 60_open_points

Status: partial (done: 7 items, time box not exhausted, the rest need downloads, keys or decisions)
Start 02:13, end 02:17. Commit: 3811d4d. Packages installed: none.

## Done (code + test + tick in TODO.md)
- `find_tool` (util/cli_runner) also searches ~/.TinyTeX/bin/*; test_cli_runner_tinytex.py.
- n8n `delete_workflow` (deactivate, then delete); fake-server test. Not run live.
- Dask `_require_df` returns the frame; pyspark `head`/`describe` return pandas (fake Spark frame, no JVM).
- PII `detect(merge_overlaps=True)` (opt-in, default unchanged so README output stays true); helper tested without Presidio construction.
- ragas_adapter docstring corrected (VERIFIED.md says verified live).
- catboost_info/ added to .gitignore and untracked (git rm --cached; files stay on disk).

## Skipped
- Orphan H2O JVM pid 154323: killing a process by PID I did not start; left to Greg.
- pip pins, duckdb<2, README engine list, Langfuse v4, Pinecone/Lantern, kaleido, TrOCR LoRA (2.4 GB), model/key/decision items.
- Polish phone checksum, spaCy provider refactors: larger design work, not started.

## Follow-ups
- Pylint on the new tests only flags package-resolution E0611 (as for neighbouring tests).
