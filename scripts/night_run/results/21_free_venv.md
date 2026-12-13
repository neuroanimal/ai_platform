# 21_free_venv

- Status: **partial** (3 of 6 package groups failed to install on Python 3.13)
- Start 2026-12-13 21:39, end about 22:05 (CET)
- Commit: see `git log` ("feat(venv): independent .venv.ai-free ...")

## Done
- Created `/home/estagrz/repo/.venv.ai-free` (pyenv 3.13.2, no symlinks, no constraints). Free disk 648 GB before and after; venv 1.3 GB.
- Installed: `-e ai_platform --no-deps`, pytest, pytest-xdist, numpy, scikit-learn, pandas; `crewai` 1.15.52; `langchain-openai` 1.8.9 + `langchain` 1.6.0; `autogluon.tabular` 1.6.3 (downgraded pandas to 2.3.3, scikit-learn 1.9.1). No torch pulled.
- `automl.py`: backends `autogluon` (verified, tests pass), `pycaret`, `autosklearn` (written from documented API, NOT verified, libraries not installable).
- `langchain_adapter.py`: new config path `prompt` + `chat_openai` (langchain-openai ChatOpenAI against an OpenAI-compatible URL).
- Tests `test/functional/integration_test/test_free_venv_live.py`: 4 pass in free venv (AutoGluon AutoML, CrewAI crew vs Ollama qwen2.5:0.5b, langchain-openai vs Ollama /v1); in `.venv.ai313` 2 pass, 2 skip.
- `PYTHON_VERSIONS.md` section for the venv; TODO.md follow-up.

## Failed installs
- `pycaret`: builds pandas from source, C compile errors on 3.13.
- `auto-sklearn`: `numpy.distutils` missing (also tried setuptools<81, --no-build-isolation).
- `datapane`: needs Cython at metadata build; also failed with --no-build-isolation.

## Checks
- Back-End venv: nothing written (find -newer printed nothing); the Back-End pip was never used.
- Pylint 10.00 on automl.py; the new test file 9.9x-level (only invalid-name disabled file-wide).
- Regression: test_automl.py (non-h2o) 6 pass, test_framework_adapters 22 pass; `test_h2o_classification` fails, also on a stashed clean tree (pre-existing).
- No Docker used, nothing pushed.

## Follow-ups
- Python 3.10/3.11 venv for pycaret / auto-sklearn / datapane, then verify those two backends.
- Investigate the H2O test failure.
