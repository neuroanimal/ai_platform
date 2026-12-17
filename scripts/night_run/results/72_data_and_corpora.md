# 72_data_and_corpora

Status: done. Start 11:14, end 11:20 (2026-12-17).

## Done
- `pyproject.toml`: new extra `ibis` = `ibis-framework[duckdb]>=12.0.0,<13` and `duckdb>=1.5.0,<2`, with a comment.
  Why: ibis 12's own metadata allows any duckdb >= 0.10.3 (checked), so the pin is a precaution; only duckdb 1.5.6 was tested.
- `text/corpora.py`: `parse_sjp_odmiany(lines)` -> `(base, forms)`, `SJPInflections` (`forms(base)`, `bases(form)`), `load_sjp_odmiany(path)` (zip or txt, merges homographs, `None` if absent).
  Test: `test_corpora_sjp_odmiany.py` on a 50-line sample (3 passed).
  Decision/limitation: line format assumed to be `base, form, form` (comma separated). The real odmiany `odm.txt` is not cached (`/tmp/sjp12/sjp.zip` is the "growy" list), so the parser was NOT run on the real file.
- `engine/pipeline/data_quality.py`: `check(frame, backend="great_expectations")`, used only when `great_expectations` is already installed (it is: 1.25.0, not installed by me); otherwise ImportError. Regex is anchored to match the pandas backend. Test compares both backends on one frame (pass/fail and counts equal).
- Bug found and fixed on the way: the pandas `regex` rule crashed with TypeError on a column holding nulls under pandas 3 (NaN stayed float after `astype(str)`).
- `test/functional/integration_test/test_fetch_text_live.py`: live `fetch_text` on en.wikipedia (Python page); skips without network. It passed here (live), a few KB of traffic.

## Skipped / not verified
- Real odmiany file (see above). GX `range` on non-numeric text differs from pandas (documented in the module docstring).
- Pylint: the two modules score 10.00. The new test files only show import-error for `ai_platform.backend` (the same happens for existing test files; pylint environment, not code).

## Packages installed
None. Back-End venv untouched.

## Commit
ccc8e11 (feat(data) ...). Not pushed.

## Follow-ups
- Run `load_sjp_odmiany` on a real odmiany zip (12.8 MB, see `SJP_SOURCES`) and fix the line format if it differs.
