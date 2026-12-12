# 01_cleanup

- Status: done
- Start 00:26, end about 00:40 (CET, 2026-12-13)
- Done:
  - README.md: section "AI algorithms" (module list, 3-line example, test commands), before "Browser chat".
  - explainable_ai.py: shap, lime, sklearn tree/forest, networkx and pgmpy are now lazy. Flags come from `_optional.installed`, modules from `_optional.require` inside the methods. Flag names and `CAUSAL_AVAILABLE` kept.
  - Result: importing `ai_algorithms` plus `explainable_ai` loads none of torch, pgmpy, shap, lime, tensorflow, networkx, and gives no FutureWarning.
  - New test `test_import_ai_algorithms_is_lazy_and_silent` in `test_ai_algorithms_optional_imports.py`.
- Tests: optional_imports + extensions, 26 passed.
- Smoke by hand: tree/forest rules, SHAP, build_dag, PC work.
- Skipped: Pylint of explainable_ai.py (pre-existing 8.17/10: bare except, names X/G); file is not new, left as is.
- Pre-existing defects found (verified LIME on the original code via git stash), written to TODO.md:
  LIME `lime_explanation` crash, `build_scm` with deprecated BayesianNetwork, PC FutureWarning at run time.
- Packages installed: none. Docker: not used. Back-End venv: untouched.
- Commit: 9e33b2f (feat), result file in a second commit.
- Follow-ups: the three defects above.
