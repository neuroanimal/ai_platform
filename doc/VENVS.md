# The four venvs

All live under `~/repo/`. Details of every install, failure and trap are in
[PYTHON_VERSIONS.md](../PYTHON_VERSIONS.md); this page is the overview.
Sizes are real disk use (`du --one-file-system`, symlinks not followed), measured 2026-12-14.

| venv | Python | how built | what lives there and why | size | activate | tests that belong to it |
|---|---|---|---|---|---|---|
| `.venv.ai313` | 3.13.2 | **1279 packages symlinked** from the CFG Back-End venv; `pip.conf` applies `be_constraints.txt` | the main development venv: ML stack, LLM, RAG, vector DBs, charts, speech; constrained so a conflicting install fails instead of changing the Back-End | 4.1 GB | `source ~/repo/.venv.ai313/bin/activate` | `test/` as a whole; `make test-all-venvs` runs `test/basic-structural/` |
| `.venv.ai-free` | 3.13.2 | plain `venv`, no links, no constraints | packages that conflict with the Back-End pins: CrewAI, langchain-openai, AutoGluon, SMAC, Prefect, BentoML, TabPFN | 2.9 GB | `source ~/repo/.venv.ai-free/bin/activate` | `test/functional/integration_test/test_free_venv_live.py` (needs Ollama with `qwen2.5:0.5b` for the CrewAI and langchain tests) |
| `.venv.ai311` | 3.11.14 | plain `uv` venv (interpreter from `uv python install 3.11`) | packages that need Python <= 3.11: PyCaret, Datapane | 1.1 GB | `source ~/repo/.venv.ai311/bin/activate` | `test_py311_venv_live.py` and `test_visualization_adapters.py` (no xdist installed) |
| `.venv.ai39` | 3.9.25 | plain `uv` venv (interpreter from `uv python install 3.9`) | packages that need Python 3.9: auto-sklearn, polyglot, AllenNLP | 1.4 GB | `source ~/repo/.venv.ai39/bin/activate` | `test/functional/integration_test/test_py39_venv_live.py` |

Rules:

- Never use `.venv.ai-free`, `.venv.ai311` or `.venv.ai39` for Back-End work. They cannot damage it, and
  it does not know them.
- In `.venv.ai313`, `pip install --dry-run` first; a package that would write through a symlink into the
  Back-End venv is refused by the constraints (check with `find .../backend/.venv -newer <marker>`).
- `ai_platform` is installed editable in the 3.13 venvs. In `.venv.ai311` and `.venv.ai39` `pip install -e`
  is refused (`requires-python >= 3.13`), so the editable finder and the two `.pth` files were copied.
- The venv-specific test files use `importorskip`, so run in another venv they skip instead of failing.

## Testing all of them

```bash
make test-all-venvs            # or: scripts/test_all_venvs.sh [venv-name ...]
```

Each venv runs its own tests with its own python (`-n 8` where `pytest-xdist` is installed), a venv that
does not exist is skipped, and a summary table is printed. The exit code is 1 if any venv failed.
`VENV_TEST_TIMEOUT` (seconds, default 600) limits each venv. A full run takes about 9 minutes.
