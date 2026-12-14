# Python Version Strategy

Overview of the four `.venv.ai*` venvs and the command that tests them all: [doc/VENVS.md](doc/VENVS.md).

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

Added 2026-12-14 (night run 45): `smac` 2.4.1, `prefect` 3.9.8, `bentoml` 1.4.40, `tabpfn` 10.3.0 with CPU
`torch` 2.15.0 from `https://download.pytorch.org/whl/cpu` (209 MB; the default wheel is 539 MB plus CUDA
libraries). `pip check` now also lists `langroid` wanting `redis<6` against Prefect's `redis` 8.2.0 (not used by
our code). TabPFN v2 weights (29 + 44 MB) live in `~/.cache/tabpfn`; v2.5 and later are gated (browser licence).
Prefect 3 writes to `~/.prefect` unless `PREFECT_HOME` is set.

Torch was not installed at first (the `autogluon.tabular` meta-package did not pull it; the CPU index was not needed). The `automl.py` backends
`pycaret` and `autosklearn` are written against the documented API only and are **not verified**.

Run its tests (they `importorskip`, so the same file skips in `.venv.ai313`):

```bash
cd ~/repo/github/ai_platform
OMP_NUM_THREADS=2 ~/repo/.venv.ai-free/bin/python -m pytest --import-mode=importlib -q -p no:cacheprovider \
    test/functional/integration_test/test_free_venv_live.py
```

The CrewAI and langchain-openai tests need Ollama with `qwen2.5:0.5b`.

## `.venv.ai311` (Python 3.11.14, independent, added 2026-12-14)

`~/repo/.venv.ai311` is a plain `uv` venv with **no symlinks to the Back-End venv and no
constraints file**, for the packages that need Python <= 3.11. Do not use it for Back-End work.

The interpreter came from `uv python install 3.11` (python-build-standalone, no sudo, no compiling;
about 92 MB under `~/.local/share/uv/python`, the one download of that step). The venv itself is
about 1.1 GB.

| package | result |
|---|---|
| `pytest`, `ai_platform` | installed. `pip install -e` is refused (`requires-python >= 3.13`), so the editable finder and the two `.pth` files were copied from `.venv.ai313` (the finder maps `ai_platform` to `code/`) |
| `pycaret` 3.3.2 | installed (numpy 1.26.4, scikit-learn 1.4.2); needed `six` added by hand; `automl.py` backend `pycaret` verified for classification and regression |
| `datapane` 0.17.0 | installed; needed `pyarrow<15` (pyarrow 26 requires numpy 2, pycaret needs numpy 1); `DatapaneAdapter` writes a report page. The page loads its JS and CSS from `datapane-cdn.com`, so rendering was not checked |
| `auto-sklearn` 0.15.0 | FAILED: needs `swig` (pip `swig` fixes that) and `setuptools<58` for the metadata, then `scikit-learn` 0.24.2, which has no Python 3.11 wheel and does not build (Cython error). Needs Python 3.9: done in `.venv.ai39` below, backend verified there |

Run its tests (they `importorskip`, so they skip in the other venvs):

```bash
cd ~/repo/github/ai_platform
OMP_NUM_THREADS=2 ~/repo/.venv.ai311/bin/python -m pytest --import-mode=importlib -q -p no:cacheprovider \
  test/functional/integration_test/test_py311_venv_live.py \
  test/basic-structural/static/basic_unit_test/common/test_visualization_adapters.py
```

## `.venv.ai39` (Python 3.9.25, independent, added 2026-12-14)

`~/repo/.venv.ai39` is a plain `uv` venv with **no symlinks to the Back-End venv and no constraints
file**, for the packages that need Python 3.9. Do not use it for Back-End work. The interpreter came
from `uv python install 3.9` (86 MB on disk, one download); the venv is about 1.4 GB (torch 161 MB,
torchvision 14 MB, the rest under 15 MB each). `/mnt/c` stayed at 152 GB free.

`ai_platform` is wired as in `.venv.ai311` (`-e` is refused by `requires-python >= 3.13`): the editable
finder and the two `.pth` files were copied from that venv. Pins kept in `/tmp/c39.txt` while installing:
`numpy==1.23.5 scipy==1.9.3 pandas==1.5.3 scikit-learn==0.24.2` (without them auto-sklearn's resolve
picked numpy 2.0.2, which scikit-learn 0.24 cannot use).

| package | result |
|---|---|
| `pytest`, `pytest-xdist`, `swig`, `setuptools<58` | installed |
| `auto-sklearn` 0.15.0 | installed (pyrfr built with the pip `swig`); `automl.py` backend `autosklearn` verified for classification and regression. Two fixes: `memory_limit=None` fails an assert in 0.15 (now 3072), and a script that calls it needs an `if __name__ == "__main__"` guard because dask spawns processes |
| `polyglot` 16.7.4, `PyICU` 2.17, `pycld2`, `morfessor` | installed; PyICU built against the system ICU 74.2 headers (no sudo needed). Language detection, sentence and word splitting work. **The model server `polyglot.cs.stonybrook.edu` answers 403 on every path** (and `index.json` only survives in the Wayback Machine), so NER, transliteration and morphology models for pl and en could not be fetched (they are small: ner2 about 265 kB, morph2 about 115 kB, transliteration2 pl 212 kB) and `polyglot_nlp.py` leaves those three unverified |
| `allennlp` 2.10.1 | installed with the CPU index `https://download.pytorch.org/whl/cpu` (torch 1.11.0+cpu). Needed `pydantic<1.9` and `typing-extensions==4.5.0` by hand (spacy 3.2 fails to import otherwise). `allennlp-models` (pretrained predictors) was not installed; `text/allennlp_wrapper.py` trains a bag-of-embeddings classifier on a toy set instead, nothing downloaded |

Run its tests (they `importorskip`, so they skip in the other venvs):

```bash
cd ~/repo/github/ai_platform
OMP_NUM_THREADS=2 ~/repo/.venv.ai39/bin/python -m pytest --import-mode=importlib -q -p no:cacheprovider \
  test/functional/integration_test/test_py39_venv_live.py
```
