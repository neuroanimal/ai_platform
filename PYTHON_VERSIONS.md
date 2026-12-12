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

```bash
source ~/repo/.venv.ai313/bin/activate
pytest --import-mode=importlib test/basic-structural/
```
