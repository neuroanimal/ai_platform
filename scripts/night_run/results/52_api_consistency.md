# 52_api_consistency

Status: done. Start 21:38, end about 21:55 (2026-12-14).

Done:
- AST inventory of 282 public callables, written to doc/arch/AI_ALGORITHMS_API.md with decisions.
- 34 hand-written ImportError messages now read "<pkg> required (pip install <pkg>)" (same prefix as before).
  Two existing tests that compared the whole text were updated.
- random_state accepted as alias of seed in simclr (operations), ToyDDPM (init and sample), AllenNLPTextClassifier.
- New test test/basic-structural/test_ai_algorithms_api_consistency.py (3 tests).

Skipped (recorded as open items in the doc): X/data renaming (follows the sklearn split, would break callers),
SimCLR class alias, replacing the hand-written errors by require(), annotating 38 functions, docstring Args/Returns everywhere.
Note: test_automl h2o test failed once under -n 8 (server start under load), passes alone with the change (41 s).
The new test file's pylint run reports import errors only because pylint cannot resolve the ai_platform package; not scored 10.00 by that tool.

Packages installed: none. Commit: 95ef0bd. Not pushed.
