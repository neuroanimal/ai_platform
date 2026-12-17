# 59_test_all_venvs_refresh

Status: done. Start 01:43, end about 01:57 (2026-12-17).

`make test-all-venvs` (about 9 minutes), no failures, so no code changes were needed:

| venv | python | xdist | result | time |
|---|---|---|---|---|
| ai313 | 3.13.2 | -n 8 | 770 passed, 3 skipped | 227 s |
| ai-free | 3.13.2 | -n 8 | 17 passed | 192 s |
| ai311 | 3.11.14 | none | 34 passed, 16 skipped | 20 s |
| ai39 | 3.9.25 | -n 8 | 7 passed, 3 skipped | 67 s |

- `scripts/build_verified.py` rerun: VERIFIED.md and VERIFIED.html came out identical (no diff).
- TODO.md: added a ticked "Venv refresh" item at the top of "Next, in this order"; order and "Decisions needed" untouched.
- Packages installed: none. Downloads: none. Back-End venv not touched. C: free 155 GB.
- Skips were not inspected one by one; they are the existing clean skips (missing servers, models, libraries).
- `scripts/night_run/results/summary.md` was modified before this task by another step; left unstaged.
