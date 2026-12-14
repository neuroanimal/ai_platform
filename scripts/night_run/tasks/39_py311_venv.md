TODO "Next" item 1: PyCaret, auto-sklearn, datapane need Python <= 3.11.
- Get a Python 3.11 interpreter WITHOUT sudo and without compiling: `uv python install 3.11`
  (install `uv` into `.venv.ai313` first if missing; record download sizes). If that fails, record and stop.
- Create `/home/estagrz/repo/.venv.ai311` (no links, no constraints). Disk: check `df -h /mnt/c`
  before; stop under 100 GB free. Install `-e <repo> --no-deps`, pytest, then `pycaret`, `auto-sklearn`,
  `datapane` (dry-run with `--report` first, record sizes).
- Verify the `pycaret` and `autosklearn` backends of `automl.py` and add datapane to the reporting
  adapters if it installs. Tests skip outside this venv. Document the venv in PYTHON_VERSIONS.md.
- Fix the stale `doc/AUTOML.md` reference in the docstring (write the doc or remove the reference).