# 39_py311_venv

- Status: **partial** (pycaret and datapane done, auto-sklearn failed)
- Time: 2026-12-14 07:47 to about 08:10
- Commit: 5308cbf

## Done
- `uv` was already present (0.9.29). `uv python install 3.11` gave CPython 3.11.14: the only download of that
  step, about 92 MB (100 MB on disk in `~/.local/share/uv/python`).
- Venv `~/repo/.venv.ai311` (1.1 GB, no links, no constraints). C: free 156 GB before, 154 GB after.
- Installed: pytest, pycaret 3.3.2, datapane 0.17.0; extra by hand: `six` (missing in pycaret's scikit-plot),
  `pyarrow<15` (pyarrow 26 needs numpy 2, pycaret needs numpy 1). `ai_platform` could not be installed with
  `pip install -e` (requires-python >= 3.13), so the editable finder and .pth files were copied from .venv.ai313.
- `automl.py` pycaret backend: run for real, classification and regression pass
  (`test/functional/integration_test/test_py311_venv_live.py`, skips elsewhere).
- New `code/common/visualization/datapane_adapter.py` (DatapaneAdapter, .html) with a test; Pylint 10.00 (import errors of
  the package path disabled, same as for the neighbouring adapters).
- Docstring of `automl.py`: the dead `doc/AUTOML.md` reference was already gone; the text now says which venv verifies what.
- Updated PYTHON_VERSIONS.md, TODO.md (item 1), VERIFIED rows (regenerated), visualization README.

## Failed / skipped
- **auto-sklearn**: sdist metadata needs `setuptools<58` and `swig` (pip swig works), then it wants scikit-learn 0.24.2,
  which has no cp311 wheel and fails to build (Cython). Needs Python 3.9. Uninstalled again; backend stays unverified.
- datapane report page: the file content is tested, rendering is not: it loads JS/CSS from datapane-cdn.com.

## Back-End venv
No install touched `.venv.ai313`, so the marker check was not needed.

## Follow-ups
- Python 3.9 venv for auto-sklearn (about 100 MB interpreter), if wanted.
- Check that datapane-cdn.com is still served.
