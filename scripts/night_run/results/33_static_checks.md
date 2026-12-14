# 33_static_checks

Status: done. Start 02:39, end about 02:55 (2026-12-14).

Counts before and after: ruff 17 (the 4 E722 of the earlier note were already gone) to 0;
ty 39 to 0; pyrefly 1 error to 0 (pyrefly reports 107 suppressed, unchanged config).

Real defects fixed:
- `FeatureResult` had no `metadata` field but `hog_features` passes it: every call raised TypeError.
  Added `metadata: Optional[Dict] = None` (add-only). Only caller is `hog_features`. New test
  `test_computer_vision_hog.py` (fails before, passes after).
- `ensemble_anomaly(methods: list = None)` now `Optional[list]`.
- `OxigraphGraph._pattern` returned a variable-length tuple for a 3-tuple annotation; now unpacks to 3 values (same result).
- Unused imports removed (typing names, skimage `feature`, `morphology`).

Suppressions (commented, each with a reason on the line): 8 F401 availability probes in
`check_dependencies` (`# noqa: F401`); 30 `# ty: ignore[rule]` for Optional attributes set by
fit()/_load(), optional libraries not installed (pycaret, autosklearn, autogluon), OpenCV stub gaps,
and DataFrame/ndarray unions in `ai_algorithms_api.forecast` (those are arguably real type looseness,
left as is: no behaviour change allowed).

Tests: test/basic-structural/static/basic_unit_test/backend 244 passed (before the new test). Packages installed: none.
Commit: c47e3d9. Follow-up: narrow the Optional attributes properly instead of ignoring (optional).
