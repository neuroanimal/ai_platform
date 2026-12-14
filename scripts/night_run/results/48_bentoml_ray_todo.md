# 48_bentoml_ray_todo

Status: done. Start 13:05, end about 13:20 (2026-12-14).

## Done
- TODO.md: added "Diachrony - continue later" (corpora used so far, next options, nothing done);
  recorded under Decisions that paid LLM APIs stay verified with fakes only (Greg, 2026-12-14);
  replaced the BentoML/Ray/Prefect/NLI "decision needed" items by one "Done" line (night runs 45-47);
  ticked off auto-sklearn (night run 44) in the free-venv item.
- scripts/build_verified.py: added the missing Ray row (night run 46); regenerated doc/VERIFIED.md and .html.
- Tests of tasks 44-47, each with its own venv:
  - .venv.ai39: test_py39_venv_live.py 4 passed
  - .venv.ai-free: test_free_venv_live.py 17 passed (whole file)
  - .venv.ai313: test_ray_adapter, test_zero_shot_methods, test_py39_venv_live, test_free_venv_live: 11 passed, 16 skipped
    (skips are the tests for libraries that live only in other venvs, e.g. bentoml)
  Prefect ran with PREFECT_HOME=/tmp/prefect_home.

## Skipped
- Diachrony work itself (by instruction). No packages installed, no downloads, no Docker.

## Follow-ups
- Stage 47 follow-ups remain in TODO.md item 0; ty/pyrefly on new code in item 1b.
- summary.md has an uncommitted change from the night-run driver; left alone.
