# 57_demo_interactive_pyodide

Status: done. Start 01:19, end 01:42 (CET, 2026-12-17).

## What was done
- Page `ai_platform/interactive/index.html` in the Pages repo (`~/repo/github/neuroanimal.github.io`), commit `52780df` (not pushed). Source of the page: `scripts/interactive_demo/index.html`; built by `scripts/build_interactive_demo.py <pages>/ai_platform/interactive`.
- Six demos, each a labelled form, a Run button, prefilled example, output in a `pre` with `aria-live="polite"`, global `role=status` line: RVM regression (`supervised/rvm.py`), genetic algorithm (`evolutionary/genetic.py`, DEAP), rules and forward chaining (`knowledge/knowledge_base.py`), knapsack greedy vs DP, LCS (`algorithms/`), tokens + n-grams + TF-IDF (`text/text_mining.py`).
- Static page links to it (one-line change in `scripts/build_demo_page.py`, static page rebuilt; diff is that single line).
- Playwright test `test/functional/integration_test/test_interactive_demo.py`: loads the page headless, runs all six demos, checks the outputs, an invalid input (error shown in the output region, page keeps working), and Enter-key submission. Passed (about 14 to 28 s with the CDN cache; 1st run downloaded). Pylint 10.00/10 for the two new Python files.

## Decisions
- Pyodide is loaded from jsDelivr, v0.27.7 (HEAD sizes checked first): runtime wasm 10.1 MB + stdlib 2.4 MB, numpy 3.1 MB, so about 16 MB for any demo; scikit-learn + SciPy + OpenBLAS + joblib + threadpoolctl 26.1 MB more for RVM and TF-IDF. The page says so and downloads nothing before Run is pressed.
- Python files are COPIED unmodified into `py/` (not fetched from raw GitHub): same origin, no CORS, pinned to the tested version, works though the commit is unpushed or the repo private, and LICENSE (LGPL-2.1) + NOTICE.txt travel with them. `py/manifest.json` lists them. `__init__.py` of `ai_algorithms`, `knowledge`, `supervised`, `text` are empty stubs (real ones import libraries missing in the browser); this is stated in the notice.
- DEAP is not in the Pyodide list; its 93 KB pure wheel installs via micropip from PyPI, but 1.4.4 lists `moocore` (compiled, no browser build) as a dependency and imports it in `deap.tools.indicator`. Installed with `deps=False` and an empty `moocore` stub module (only hypervolume uses it; GA does not). Stated on the page.
- GA objective is a choice of three test functions, not free-form eval.

## Traps found
- `type=number` with `min=0.01 step=0.05` made 0.5 invalid, so the browser silently blocked the form submit (RVM looked hung). Use `step="any"`.
- Demo Python executes at boot, so imports of scikit-learn/DEAP must be inside the `run_*` functions.

## Network / packages
- Downloaded once into `/tmp/aip_pyodide_cache` (about 29 MB, used by the test so reruns cost nothing) plus DEAP 93 KB. No Python package installed; Back-End venv not touched.
- Not tested: real browsers other than headless Chromium; the live Pages deployment (not pushed). The first-load time for a visitor on a slow link is not measured. No plot is drawn; outputs are text tables.

## Follow-ups
- Push the Pages repo commit `52780df` after a look (Greg).
- Possible next versions: SVG/canvas plot for RVM and GA history, a Viterbi demo, a Web Worker so the page stays responsive during long runs (Pyodide currently runs on the main thread).
