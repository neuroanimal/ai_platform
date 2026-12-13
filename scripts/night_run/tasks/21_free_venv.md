Second venv for packages that conflict with the CFG Back-End pins (approved by Greg 2026-12-13).
- Create `/home/estagrz/repo/.venv.ai-free` with `/home/estagrz/.pyenv/versions/3.13.2/bin/python -m venv`.
  NO symlinks to the Back-End venv, NO constraints file: it is a plain, independent venv.
  Install `-e /home/estagrz/repo/github/ai_platform --no-deps` plus `pytest pytest-xdist numpy
  scikit-learn pandas`, then: `crewai`, `langchain-openai langchain`, `autogluon.tabular`,
  `pycaret`, `auto-sklearn`, `datapane`. One `pip install` per package group, each with
  `timeout 600`; record each success/failure. Torch only if a package pulls it: then use the
  CPU index (`--index-url https://download.pytorch.org/whl/cpu`). Check `df -h /mnt/c` before and
  after; stop installing if free space drops below 140 GB.
- Wire the backends: `automl/automl.py` gains `autogluon`, `pycaret`, `autosklearn` backends
  (only used when importable); the CrewAI adapter and a `langchain-openai` path in the LangChain
  adapter get live tests against Ollama. Tests for these run with the free venv's python and
  skip in `.venv.ai313` (importorskip).
- Document the venv in `PYTHON_VERSIONS.md` (purpose, what is in it, how to run its tests).
