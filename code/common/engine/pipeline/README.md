# code/common/engine/pipeline

Small data-engineering adapters.

- `flow_adapter.PrefectFlowAdapter` runs a sequence (or DAG) of callables locally with
  Prefect. No server, no cloud: `flow.run()` executes in process.
- `data_quality.DataQualityChecker` evaluates expectations (not null, unique, range,
  regex) on a pandas DataFrame and reports a dict and an HTML table.

Prefect 1.4.1 is installed in `.venv.ai313`: Prefect 3 needs `fastapi>=0.139,<0.151`
or `>=0.165` and `click<8.2` for the early 3.0 line, which clash with the pins in
`be_constraints.txt`. The adapter uses only `Flow`, `task` and `Parameter`, which exist
in both major versions' spirit, but the import is written for Prefect 1.
