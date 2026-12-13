LaTeX charts and report tables (Greg: "all of them"): matplotlib pgf/TikZ, great_tables, datapane.
History: `~/repo/github/neuroanimal.github.io/finance/inflation/code/3_data_integration_static_07_pgf_tikz.py`
used `pgf.texsystem=pdflatex`, `text.usetex=True`, `pgf.rcfonts=False` and never produced output (no TeX on
this machine; `pdflatex` and `kpsewhich` are missing). There is no sudo.
- Install TeX in user space: TinyTeX (`https://yihui.org/tinytex/install-bin-unix.sh`, installs to ~/.TinyTeX,
  about 250 MB) and add packages with `tlmgr install pgf pgfplots xcolor type1cm cm-super underscore dvipng
  lm`. Put `~/.TinyTeX/bin/x86_64-linux` on PATH in the code that calls it (do not edit ~/.bashrc), and
  record the PATH needed in the result file.
- `code/common/visualization/pgf_matplotlib_adapter.py`: render a chart to `.pgf` (for \input in LaTeX)
  and `.pdf` via the pgf backend; prefer `pgf.texsystem="lualatex"` or `xelatex` if pdflatex has font
  problems; `text.usetex` optional. Also emit a PGFPlots `.tex` (data as a table) without matplotlib, for
  documents that want native PGFPlots. Compile a minimal `.tex` that inputs both, to prove they work.
- great_tables: adapter producing HTML and LaTeX (`GT.as_latex()`), PNG only if a browser is available
  (record if not).
- datapane: archived upstream and does not install in .venv.ai313 (ResolutionImpossible). Try it in
  `/home/estagrz/repo/.venv.ai-free` (task 21) if that venv exists; otherwise record and skip.
- Tests skip when TeX is missing. Replace the `latex` entries in `doc/` or README that claim more than works.
