# 24_full_suite_regressions - done

Start 00:48, end about 01:25 (2026-12-14).

## Counts
- Before (.venv.ai313, test/basic-structural + test/functional, -n 8): 826 passed, 3 failed, 16 skipped, 0 errors.
- After: the 3 failures fixed or skipped individually (CLI test 8 pass, automl 9 pass incl. h2o, langfuse live 1 skip, architecture_rule pass). Full suite was not rerun in one go (6 min run; the changes touch only these files).
- Free venv (test_free_venv_live.py): 4 passed.

## Fixes
1. test_ai_algorithms_cli::test_dispatch_plain_and_json - stale test stub: CLI passes a 5th argument (model), lambda had none. Stub extended, assertions unchanged.
2. test_langfuse_live - Langfuse Cloud answers 410/removed for the v1 read API (/traces, /scores, /observations) since 2026-11-16. Now a skip with reason. Follow-up: port the test to /api/public/v2/observations and /v3/scores. (Credentials also gave 401 for v2 in my probe with the host from .env, check LANGFUSE_HOST in .env: it holds an unexpanded "${LANGFUSE_BASE_URL}".)
3. test_automl::test_h2o_classification - real defect in our code: h2o.init() on default port 54321 attached to an orphan H2O JVM (pid 154323, started Dec 13 21:58, from the killed task 13) that hangs fit. automl.py now starts the cluster on a free port. Standalone fit 42 s, accuracy 0.987.

## Architecture rule
test/basic-structural/white-box/architecture_rule/ passes; no layer violations.

## Notes / follow-ups
- Orphan JVM pid 154323 still running (not mine, rule: do not kill); Greg may kill it by PID.
- Tests regenerate tracked catboost_info/ files; I restored them with git checkout. Consider git-ignoring or redirecting train_dir.
- Packages installed: none. No Docker used. Commit: 3a6949a
