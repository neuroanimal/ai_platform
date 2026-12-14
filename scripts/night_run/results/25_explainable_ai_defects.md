# 25_explainable_ai_defects

Status: done
Start 01:13, end 01:19 (2026-12-14)

## Done (tests first; 4 of 5 new tests failed before the fix, the fifth guards the except change)
- `lime_explanation`: crash `ValueError: 'a > 0.68' is not in list`. `as_list()` labels weights with
  conditions, not feature names. Now reads indexes from `explanation.as_map()` (classification and regression tested).
- `build_scm`: `BayesianNetwork` raises ImportError in the installed pgmpy; now `DiscreteBayesianNetwork`.
- `causal_discovery_pc`: FutureWarning (import of `pgmpy.estimators`, deprecated PC) removed by using
  `pgmpy.causal_discovery.PC(significance_level=alpha).fit(df).causal_graph_`. Run with warnings as errors.
- Pylint 8.11 -> 10.00: bare excepts became `except Exception` with an inline disable (a failing explainer
  or model is deliberately a fallback / zero gradient), local names made snake_case, import order, pandas
  via `require`, `elif` after return, long lines wrapped. File-level disables: `invalid-name` (X, G, sklearn and
  networkx conventions) and `missing-class-docstring` (plain result dataclasses). No comment removed.
- New test file: `test/basic-structural/static/basic_unit_test/backend/test_explainable_ai_defects.py` (5 tests, pass).
  Related tests (`test_ai_algorithms_extensions`, `test_ai_algorithms_optional_imports`) pass: 35 passed.

## Decisions / notes
- PC's `estimate()` old default significance and variant differ from the new class; `show_progress=False` set.
  Edges returned come from a PDAG (may include both directions for undirected edges), as before.
- Nothing skipped. No packages installed, no downloads, no Docker.

## Commits
ffac6e2, 04e738d (code and tests); result file committed separately.

## Follow-ups
- None required.
