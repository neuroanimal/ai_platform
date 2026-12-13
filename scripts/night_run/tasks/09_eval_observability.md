G7: evaluation and observability.
- Adapters exist for deepeval, ragas, langsmith, mlflow in `code/common/evaluation/`.
  Install `deepeval`, `ragas`, `langfuse` (dry-run each); mlflow and evidently are installed.
- Verify deepeval and ragas adapters live with Ollama as the judge model (small
  dataset of 3 questions); add `langfuse_adapter.py` (trace export, works against a
  Langfuse server in Docker if it starts within 10 minutes, else unit-tested with a fake)
  and `evidently_adapter.py` (data drift report between two DataFrames, HTML output).
- A previous attempt (2026-12-13, interrupted by the machine sleeping) left
  uncommitted `code/common/evaluation/langfuse_adapter.py` and `evidently_adapter.py`:
  review and finish them rather than starting over. Do NOT start a Langfuse server in
  Docker this time (its ClickHouse image did not pull); test Langfuse with a fake only.
- mlflow: log a run of one ai_algorithms model to a local `mlruns` under /tmp and read it back.
