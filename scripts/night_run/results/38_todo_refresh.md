# 38_todo_refresh

Status: done. Start 03:34, end about 03:48 (2026-12-14).

## Tests
All test files changed by tasks 33-37 (`git diff --name-only a6e4683 HEAD -- test`, 10 files) run together with `-n 8`:
113 passed, 9 skipped, 0 failed (244 s). The skips are the live tests whose library is absent in .venv.ai313
(crewai, langroid and similar, which live in .venv.ai-free). No regressions, so no code was changed.

## Documents
- `scripts/build_verified.py`: diachrony row updated (task 37), new rows for static checks (task 33) and for the
  CLI/MCP/REST wiring, API key and LiteLLM provider (task 34, status fakes only). Pylint 10.00/10.
  `doc/VERIFIED.md` and `doc/VERIFIED.html` regenerated.
- `TODO.md`: item 2 ticked; agent adapters and RAG lines corrected after task 36 (six verified, AutoGPT, Canopy,
  Verba, Embedchain not); H2O orphan noted as still running. Order and "Decisions needed" untouched.

## Skipped
- Did not kill the orphan H2O JVM (pid 154323): not started by this task. Greg to kill it by PID.
- `scripts/night_run/results/summary.md` had uncommitted changes before this task; left untouched.

## Packages installed
None. C: free space 156 GB.
