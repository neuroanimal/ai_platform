# 51_venv_guide - done

Start 2026-12-14 21:27, end about 21:42. Commit: 98ec68e.

## Done
- `doc/VENVS.md`: table of the four venvs (Python, build, content, size, activation, tests), rules, usage.
  Linked from README.md and PYTHON_VERSIONS.md.
- `scripts/test_all_venvs.sh` and `make test-all-venvs` (added to .PHONY): per venv its own python, `-n 8`
  only where xdist imports, skips missing venvs, 10 min timeout per venv (VENV_TEST_TIMEOUT), summary table,
  exit 1 on any failure.
- Test sets: ai313 = test/basic-structural/; ai-free = test_free_venv_live.py; ai311 = test_py311_venv_live.py +
  test_visualization_adapters.py; ai39 = test_py39_venv_live.py.

## Run (9 min 26 s)
| venv | python | xdist | result | time |
|---|---|---|---|---|
| ai313 | 3.13.2 | -n 8 | 767 passed, 3 skipped | 217s |
| ai-free | 3.13.2 | -n 8 | 17 passed | 261s |
| ai311 | 3.11.14 | none | 34 passed, 16 skipped | 23s |
| ai39 | 3.9.25 | -n 8 | 4 passed, 3 skipped | 65s |

## Notes
- No packages installed, nothing downloaded. Sizes in VENVS.md are from du without following symlinks.
- ai311 has no pytest-xdist, so it runs serially (not installed, to avoid changes).
- The ai313 test set is only basic-structural; the live tests (servers, Ollama) are not part of the one command.
- summary.md was modified by someone else and left uncommitted.

## Follow-ups
- Optionally install pytest-xdist in .venv.ai311.
