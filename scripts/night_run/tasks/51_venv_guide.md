A guide to the four venvs and one command to test them all.
- `doc/VENVS.md` (+ link from README and PYTHON_VERSIONS.md): table of `.venv.ai313`, `.venv.ai-free`,
  `.venv.ai311`, `.venv.ai39` - Python version, how built (links/constraints or plain), what lives there and
  why, size on disk, how to activate, which tests belong to it.
- `make test-all-venvs` (and `scripts/test_all_venvs.sh`): runs each venv's own tests with its python
  (`-n 8` where xdist is installed), prints a summary table; skips a venv that does not exist.
- Run it once; record the table in the result file.