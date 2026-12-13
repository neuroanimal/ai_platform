# 23_latex_tables

Status: done (datapane skipped)
Start 22:23, end about 22:40 (2026-12-13). Commit: e8068cf

## Done
- TinyTeX installed in user space (`~/.TinyTeX`, installer from yihui.org; it also put symlinks such as latexmk in `~/.local/bin`).
  Packages added with tlmgr: pgf pgfplots xcolor type1cm cm-super underscore dvipng lm booktabs multirow fontspec tools caption colortbl array amsmath.
  `longtable` is not a package of its own (it is in `tools`).
- PATH needed: `export PATH=$HOME/.TinyTeX/bin/x86_64-linux:$PATH`. The pgf adapter adds it itself in-process; `~/.bashrc` untouched.
- New `code/common/visualization/pgf_matplotlib_adapter.py` (`PgfMatplotlibAdapter`): `.pgf`, `.pdf` (pgf backend, `texsystem` default lualatex; pdflatex, pdflatex+usetex and xelatex also checked by hand, all work) and a native PGFPlots `.tex` written from the data with no matplotlib or TeX. Labels are LaTeX-escaped (the pgf backend passes text to TeX unchanged, so `_` and `%` broke the build); config `raw_latex: True` disables that.
- A document that \input's the `.pgf` and the PGFPlots `.tex` compiles with lualatex (tested in pytest).
- `great_tables_adapter.py`: HTML and LaTeX already existed; `.tex` now compile-tested; PNG added via Playwright Chromium (screenshot of the table). Works here (Chromium in ~/.cache/ms-playwright); without a browser it raises VisualizationError and the test skips. The old test that expected .png to fail now uses .gif.
- README (LaTeX section) and visualization README rewritten to what works.
- Tests: `test_latex_visualization.py` (skip without TeX / browser), plus existing visualization tests: 55 passed, 1 skipped. Pylint 10.00 for the two adapters.

## Skipped
- datapane: dry-run install in `.venv.ai-free` fails again (needs Cython to build metadata, unmaintained); already recorded in PYTHON_VERSIONS.md.
- Asymptote and MetaPost (`asy`, `mpost`) not installed; their adapters in `code/common/latex/` stay untested end to end.
- `code/common/latex/` finds tools on PATH only, so it needs the PATH line above (not changed).
- Not registered in VisualizationRegistry (no registry entries exist for the other new adapters either).

## Packages
No pip installs. Back-End venv check (find -newer marker): nothing written.

## Follow-ups
- Let `latex_toolchain_support.find_tool` also look in ~/.TinyTeX.
