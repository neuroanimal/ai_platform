# ai_algorithms: API inventory and consistency decisions

Package: `code/backend/service_layer/ai_algorithms/`. Measured on 2026-12-14 with an AST
scan of every public (no leading underscore) function, method and class member.

## Inventory (numbers)

| Fact | Count |
|---|---|
| Public callables (functions and methods) | 282 |
| Without a docstring | 0 |
| Return annotation: result dataclass or other type | 213 |
| Return annotation: `dict` / `Dict` | 26 (mostly `operations.py`, the CLI, MCP and REST layer) |
| Return annotation: `tuple` | 5 |
| No return annotation | 38 |
| Parameter `X` / `data` / `y` | 51 / 33 / 36 |
| Parameter `random_state` / `seed` | 13 / 6 (before this change) |
| Parameter `n_components` | 8, all in `unsupervised` |
| Parameter `time_budget_s` | 1 (`AutoML.fit`) |

Modules: supervised, unsupervised, deep_learning, text, ocr, knowledge, automl,
explainable_ai, anomaly_detection, time_series, computer_vision, data_mining, reinforcement,
generative, evolutionary, algorithms, plus `operations.py` (JSON-friendly functions shared by
CLI, MCP, REST and Streamlit) and `_optional.py` (lazy imports).

## Inconsistencies found and decisions

| # | Finding | Decision |
|---|---|---|
| 1 | Feature matrix is `X` in `supervised`, `rvm`, `automl`, and `data` in `unsupervised`, `time_series`. | Kept. It follows the scikit-learn split: `X` with a target `y`, `data` when there is no target (clustering, reduction, one time series). Renaming would break keyword callers. Rule for new code: `X, y` for supervised, `data` for unlabelled. |
| 2 | Randomness is `random_state` in 13 places, `seed` in `simclr`, `ToyDDPM` (constructor and `sample`), `AllenNLPTextClassifier`, SMAC objective. | Fixed: `random_state` is the common name. `simclr`, `ToyDDPM.__init__`, `ToyDDPM.sample` and `AllenNLPTextClassifier.__init__` accept `random_state` as an alias; when both are given `random_state` wins. `seed` stays accepted. `SimCLR` class and the SMAC objective's inner `seed` (dictated by the SMAC callback signature) were left. |
| 3 | `n_components` | Consistent (always `n_components`, default 2 or None). Nothing to do. |
| 4 | Time limit: only `AutoML.fit(time_budget_s=...)`; other long-running calls have none. | Nothing to align yet. Rule for new code: `time_budget_s` in seconds. |
| 5 | Results: dataclasses in the classes (`*Result`, 22 of them), plain `dict` only in `operations.py`, 5 tuples. | Kept: dict is the JSON boundary, dataclass is the Python API. The 5 tuple returns and 38 unannotated functions are open items. |
| 6 | Missing library: `_optional.require` gives `<pkg> required (pip install <pkg>)`, but 34 hand-written `raise ImportError("<pkg> required")` gave only `<pkg> required`. | Fixed: all 34 now read `<pkg> required (pip install <pkg>)`; for a choice, e.g. `opencv-python or scikit-image required (pip install opencv-python scikit-image)`. The prefix is unchanged, so `match="required"` still works. Two existing tests that compared the whole text were updated. |
| 7 | Remaining deviating messages: `ruptures required for change point detection`, `SURF not available in this OpenCV build`, spaCy model message (has its own install hint), Argos `RuntimeError`. | Left on purpose: they carry more information than the template. |
| 8 | Docstrings | All 282 public callables have one. Argument and return sections are present on the new and changed functions (`simclr`, `ToyDDPM.sample`); the rest use a one-line summary. Filling in the sections everywhere is an open item. |

## Open items

- Replace the 34 hand-written `ImportError`s by `require(module, pip_name)` calls, so there
  is one place that formats the message.
- Annotate the 38 unannotated public callables; consider a result dataclass for the 5 tuples.
- Argument and return sections in all docstrings.
- Decide whether `SimCLR` (class) should also take `random_state`.

## Tests

`test/basic-structural/test_ai_algorithms_api_consistency.py` checks the `require` message,
that no hand-written `ImportError("... required")` lacks the install hint, and the
`random_state` aliases.
