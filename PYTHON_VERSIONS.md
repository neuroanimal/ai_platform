# Python Version Strategy

## Virtual Environments

This project uses two linked virtual environments to support both stable (3.13) and experimental (3.15) Python versions:

- **`.venv`** (Python 3.13) - Production, LLM, RAG, VectorDB
- **`.venv.ai`** (Python 3.15) - Experimental, Visualization, ML

## Package Compatibility

### Python 3.15 Compatible

- ✅ matplotlib, pandas, numpy, pillow
- ✅ plotly, seaborn
- ✅ scikit-learn, xgboost

### Python 3.13 Required (no 3.15 wheels yet)

- ❌ pydantic-core (used by langchain, anthropic, cohere)
- ❌ grpcio (used by qdrant-client)
- ❌ chromadb, llama-index

## Usage

```bash
# For LLM/RAG work
source ~/repo/.venv/bin/activate
pip install -e ".[llm,rag,vectordb]"

# For visualization/ML
source ~/repo/.venv.ai/bin/activate
export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1
pip install --prefer-binary -e ".[viz,ml]"
```

## Notes

The venvs share packages via symlinks where possible. Packages with compiled extensions (.so files) are version-specific and cannot be shared.

## `.venv.ai313` (Python 3.13, isolated, added 2026-12-12)

`~/repo/.venv.ai313` is the venv for ai_platform work that needs the ML stack
(scikit-learn, torch, tensorflow, transformers, stanza, spaCy, OCR, ...):

- 1279 packages are **symlinked** from the CFG Back-End venv
  (`~/repo/gerrit/ciqh.pc/backend/.venv`, same Python 3.13 ABI, so compiled
  packages work) by `~/repo/.venv.ai313/link_venv_packages.py`. The BE's `.pth`
  hooks and editable installs (cfg_core, cfg_validator, ...) are not linked, so
  the BE code is not importable here - that is the isolation.
- Packages missing in the BE venv are installed **for real** into this venv
  (lightgbm, catboost, diffusers, pgmpy, ruptures, prophet, gymnasium, deap,
  umap-learn, openai-whisper, txtai, llama-index, langchain).
- `~/repo/.venv.ai313/pip.conf` sets `constraint = be_constraints.txt` (the BE's
  `pip freeze`), so `pip install` can never upgrade or uninstall a linked
  package - that would write through the symlink into the BE venv. A request
  that needs a different version fails with `ResolutionImpossible` instead.
- Trap: a wheel that ships a top-level directory with the same name as a linked
  one writes into the BE venv. pgmpy ships `docs/` (as does udapi); after
  installing it, `docs/` in this venv was turned into a real directory and the
  BE's copy restored. After any install, check
  `find ~/repo/gerrit/ciqh.pc/backend/.venv -newer <marker>`.
- `triton` is deliberately **not** linked (moved to `disabled_links/`):
  `import tensorflow` followed by `import triton` segfaults, which crashed
  `import umap` and `import tensorflow, torch, sentence_transformers`. Torch
  here is CPU-only and does not need it. The same crash exists in the BE venv.
- Same trap with PaddlePaddle: `import tensorflow` then `import paddle`
  segfaults (the other order works). ai_algorithms therefore imports TensorFlow
  only when a method needs it, and `OCR("paddleocr")` refuses with a clear error
  when TensorFlow is already loaded.
- Installed **without dependencies** because their pins clash with the BE:
  `argostranslate` (pins stanza 1.10.1, BE has 1.15.1) and `paddlepaddle`
  (pins opt_einsum 3.3.0, BE has 3.4.0); both work with the BE versions.
- `sentencepiece` is a **local 0.2.1**, not linked: the BE's 0.2.3 needs
  protobuf >= 7 and the BE pins 6.33.6, which breaks every SentencePiece
  tokenizer (TrOCR, MarianMT). Installed with `PIP_CONFIG_FILE=/dev/null` after
  removing the symlink; `be_constraints.txt` pins 0.2.1 accordingly.
- `google`, `zope`, `opentelemetry` (namespace packages) are real directories
  with linked children, and `tests`, `docs` real and unlinked, so packages
  installed later land here and not in the BE (pgmpy wrote `docs/`,
  argostranslate `tests/` into the BE before that; both were restored).
- 2026-12-13: `openai-agents` 0.27.0 and `google-adk` 1.10.0 installed. google-adk's
  dependencies wrote ~2400 files into the BE venv through the linked `google/cloud` and
  `opentelemetry/exporter` directories (google-cloud-* packages, the GCP exporters);
  they were deleted again (the BE's own content there is only googleapis-common-protos'
  `common_resources*`, `extended_operations*`, `location`), `google/cloud` and
  `opentelemetry/exporter` here became real directories with linked children, and the
  google-cloud-* packages were reinstalled with `--force-reinstall --no-deps`.
  `langchain-openai` (needs langchain-core >= 1.9, BE has 1.2.19) and `crewai`
  (needs `json5~=0.10.0`) conflict with the constraints and are not installed.
- `instructor` 1.18.0 was installed with `--no-deps`, the one exception to the "never
  `--no-deps`" rule: `pip install --dry-run` ends in `ResolutionImpossible` because it requires
  `jiter<0.19` and the Back-End pins `jiter==0.19.0` (`be_constraints.txt`). It is the only
  conflicting requirement; the rest is already satisfied, the tests pass, and `pip check`
  reports "instructor requires jiter<0.19" - known and harmless so far. Re-check when
  instructor or the Back-End's jiter pin changes (night run task 04).
- spaCy models installed: `pl_core_news_sm`, `pl_core_news_md`, `en_core_web_sm`.
- Running the tests fast: `pytest-xdist` is installed, so
  `pytest --import-mode=importlib -n 8 test/basic-structural/` (about 4 min with
  the model tests instead of 5-6 sequentially).

```bash
source ~/repo/.venv.ai313/bin/activate
pytest --import-mode=importlib test/basic-structural/
```

## `.venv.ai-free` (Python 3.13.2, independent, added 2026-12-13)

`~/repo/.venv.ai-free` is a plain venv (`/home/estagrz/.pyenv/versions/3.13.2/bin/python -m venv`)
with **no symlinks to the Back-End venv and no constraints file**, approved by Greg on 2026-12-13.
It exists for packages that conflict with the CFG Back-End pins of `.venv.ai313`
(CrewAI needs `json5~=0.10.0`, AutoGluon wants its own pandas / scikit-learn / torch pins,
`langchain-openai` its own `openai` / `langchain-core`). Nothing here can touch the Back-End.
Do not use it for Back-End work.

What is in it (installed 2026-12-13, versions as resolved then):

| group | result |
|---|---|
| `-e ai_platform --no-deps`, `pytest pytest-xdist numpy scikit-learn pandas` | installed |
| `crewai` 1.15.52 | installed, live test against Ollama passes |
| `langchain-openai` 1.8.9 + `langchain` 1.6.0 | installed, live test against Ollama passes |
| `autogluon.tabular` 1.6.3 | installed (pulls pandas 2.3.3 and scikit-learn 1.9.1 down from the first resolve), AutoML backend test passes |
| `pycaret` | FAILED: builds pandas from source, C errors on Python 3.13 (`_PyLong_AsByteArray`) |
| `auto-sklearn` | FAILED: needs `numpy.distutils` (gone), no Python 3.13 build |
| `datapane` | FAILED: needs Cython to build metadata, unmaintained |

Torch is not installed (the `autogluon.tabular` meta-package did not pull it; the CPU index was not needed). The `automl.py` backends
`pycaret` and `autosklearn` are written against the documented API only and are **not verified**.

Run its tests (they `importorskip`, so the same file skips in `.venv.ai313`):

```bash
cd ~/repo/github/ai_platform
OMP_NUM_THREADS=2 ~/repo/.venv.ai-free/bin/python -m pytest --import-mode=importlib -q -p no:cacheprovider \
    test/functional/integration_test/test_free_venv_live.py
```

The CrewAI and langchain-openai tests need Ollama with `qwen2.5:0.5b`.
