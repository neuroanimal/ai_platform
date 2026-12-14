# AI Platform

All-purpose AI platform: traditional ML, deep learning, NLP, OCR, LLM adapters,
RAG, vector databases, agent frameworks, evaluation, speech and charts, behind
small adapter contracts.

Principles: add-only evolution, strong layer boundaries
([doc/arch/DEPENDENCY_RULES.md](doc/arch/DEPENDENCY_RULES.md)), plugin-based
extensibility, technology agnosticism.

**What really works, and what was only tried with fakes, is in
[doc/VERIFIED.md](doc/VERIFIED.md) ([HTML](doc/VERIFIED.html)).** A feature
listed below is not a promise that it was run against the real service: check
that matrix first. Optional libraries are imported lazily, so a missing one
disables only the code that needs it.

## Environments

- `~/repo/.venv.ai313` (Python 3.13): isolated venv with the ML stack, used for
  all development and tests. `pip install` is constrained by the CFG Back-End's
  pins, so a conflicting package fails instead of changing the Back-End venv.
- `~/repo/.venv.ai-free` (Python 3.13): no pins; CrewAI, langchain-openai, AutoGluon.
- All four venvs at a glance, and `make test-all-venvs`: [doc/VENVS.md](doc/VENVS.md).
- Details, failed installs and traps: [PYTHON_VERSIONS.md](PYTHON_VERSIONS.md),
  [INSTALL.md](INSTALL.md), [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

```bash
pip install -e .                 # core
pip install -e ".[llm]"          # extras: llm, ml, vectordb, rag, viz, all
make install-ml                  # other targets: see the Makefile
```

## What exists

Commands are run from the repository root with the package importable
(`pip install -e .`). Module READMEs hold the details.

| Area | Where | One command | Details |
|---|---|---|---|
| ML adapters (scikit-learn, XGBoost, LightGBM, CatBoost, PyTorch, TensorFlow, Keras, JAX, MXNet) | `code/common/ml/` | `python -m ai_platform.common.example.ml_example` | [ml](code/common/ml/README.md) |
| LLM adapters (local servers, OpenAI-compatible, hosted APIs, LiteLLM, typed answers) | `code/common/llm/` | `python -m ai_platform.common.example.llm_example` | [llm](code/common/llm/README.md) |
| LLM benchmark | `backend/.../llm_benchmark/` | `python -m ai_platform.backend.ui_layer.cli.llm_benchmark_cli list` | [cli](code/backend/ui_layer/cli/README.md) |
| RAG stacks (native, Haystack, LlamaIndex, LangChain, DSPy, LightRAG, txtai, ...) and retrieval benchmark | `code/common/rag/` | `python -m ai_platform.backend.ui_layer.cli.rag_benchmark_cli run --embedders hashing --output /tmp/r.json` | [rag](code/common/rag/README.md) |
| Vector databases | `code/common/vectordb/` | `python -m ai_platform.common.example.vectordb_example` | [vectordb](code/common/vectordb/README.md) |
| Agent frameworks | `code/common/framework/` | `python -m ai_platform.common.example.framework_example` | [framework](code/common/framework/README.md) |
| Evaluation and observability | `code/common/evaluation/` | `python -m ai_platform.common.example.evaluation_example` | [evaluation](code/common/evaluation/README.md) |
| Prompt tools, protocol adapters (MCP, ACP, A2A) | `code/common/prompt/`, `code/common/protocol/` | `python -m ai_platform.common.example.prompt_example` | module READMEs |
| Low-code platforms (n8n, Flowise, ...) | `code/common/lowcode/` | `python -m ai_platform.common.example.lowcode_example` | [lowcode](code/common/lowcode/README.md) |
| Data frame engines (pandas, Polars, Dask, DuckDB, Ibis, PySpark) and pipelines | `code/common/engine/` | `pytest --import-mode=importlib test/functional/integration_test/test_df_engines.py` | [df](code/common/engine/df/README.md) |
| Charts (Altair, Bokeh, Matplotlib, Plotly, Seaborn, plotnine, pyecharts, folium, great_tables, PGF/PGFPlots) | `code/common/visualization/` | `python -m ai_platform.common.example.visualization_example` | [visualization](code/common/visualization/README.md) |
| Speech (TTS, STT, speech-to-speech) | `code/common/speech/` | `python -m ai_platform.backend.ui_layer.cli.speech_cli list` | [speech](code/common/speech/README.md), [SPEECH.md](doc/arch/SPEECH.md) |
| NLP providers (Stanza, spaCy) | `code/common/nlp/` | `pytest --import-mode=importlib test/config/test_env/test_nlp_spacy_provider.py` | - |
| Image, video, scientific and SVG tool adapters (ImageMagick, FFmpeg, MATLAB, Octave, Inkscape, ...) | `code/common/image_tool/`, `video_tool/`, `scientific_tool/`, `svg/` | `python -m ai_platform.common.example.image_tool_example` | wrappers around programs that must be installed; see the matrix |
| LaTeX graphics (TikZ, PGF, PGFPlots, CircuiTikZ, Asymptote, MetaPost) | `code/common/latex/`, `code/common/visualization/pgf_matplotlib_adapter.py` | `python -m ai_platform.common.example.latex_example` | needs TeX on PATH (TinyTeX in `~/.TinyTeX/bin/x86_64-linux`); Asymptote and MetaPost are not installed here |
| YAML and JSON Schema tools | `code/common/engine/`, `code/common/tool/` | `python code/common/tool/yaml_cli.py in.yaml out.yaml --flavor standard-system` | [FORMAT_PROCESSING.md](doc/FORMAT_PROCESSING.md) |

### AI algorithms (`code/backend/service_layer/ai_algorithms/`)

Heavy libraries are imported on first use, so importing the package stays cheap.

| Module | Content |
|---|---|
| `supervised`, `unsupervised` | SVM, kNN, naive Bayes, perceptron, model selection; clustering, PCA, ICA, t-SNE, UMAP, autoencoder |
| `deep_learning` | CNN (torch or Lightning), RNN/GRU/LSTM, SimCLR, CLIP, LoRA, transfer learning, fastai tabular |
| `text` | zero-shot, translation, keywords, linguistic analysis, documents, PII (Polish recognizers), corpora, sentiment, diachrony (first slice), web text |
| `ocr` | Tesseract, TrOCR (`htr_model="polish"` for Polish handwriting) |
| `knowledge` | knowledge graph (rdflib, Oxigraph), ontology with reasoning, SHACL, LinkML, Wikimedia |
| `automl` | FLAML, MLJAR, H2O, AutoGluon (free venv), sklearn fallback |
| `explainable_ai`, `anomaly_detection`, `time_series`, `computer_vision`, `data_mining`, `reinforcement`, `generative`, `evolutionary`, `algorithms` | see the module docstrings |

```python
from ai_platform.backend.service_layer.ai_algorithms import SupervisedLearning
import numpy as np
X = np.random.randn(100, 4); y = (X[:, 0] > 0).astype(int)
print(SupervisedLearning().svm(X, y).train_score)
```

### Ways to reach ai_algorithms

All use the same functions (`ai_algorithms/operations.py`). They are for local use and bind
to 127.0.0.1. Only the REST API has an optional key: with `AIP_REST_API_KEY` set, every request
needs the header `X-API-Key`.

| Interface | Command |
|---|---|
| CLI (`ocr`, `translate`, `zero-shot`, `keywords`, `analyze`, `kg-query`, `greedy`, `knapsack`, `lcs`, `viterbi`, `perceptron`, `rnn`, `clip`, `simclr`, `pii`, `documents`) | `python -m ai_platform.backend.ui_layer.cli.ai_algorithms_cli keywords "Bank centralny podniósł stopy." --language pl` |
| MCP server (FastMCP, stdio) | `python -m ai_platform.backend.ui_layer.mcp.ai_algorithms_mcp_server` (always with `-m`; verified over stdio with the official `mcp` client by `test/functional/integration_test/test_interfaces_live.py`; not registered in a real kiro-cli session, whose non-interactive mode disables MCP here) |
| REST API (FastAPI, `/docs`) | `python -m ai_platform.backend.ui_layer.rest.ai_algorithms_api_server --port 8800` |
| Streamlit app | `streamlit run code/backend/ui_layer/web/streamlit_app/ai_algorithms_app.py` |
| Browser chat (streaming, documents, tools; algorithm tools with `--allow-algorithms`) | `python3 -m ai_platform.backend.ui_layer.web.chat_server`, see [chat README](code/frontend/channel/web/chat/README.md) |

MCP registration example (`~/.kiro/settings/mcp.json`):

```json
{"mcpServers": {"ai-algorithms": {
  "command": "/home/estagrz/repo/.venv.ai313/bin/python",
  "args": ["-m", "ai_platform.backend.ui_layer.mcp.ai_algorithms_mcp_server"],
  "env": {"OMP_NUM_THREADS": "2", "TF_CPP_MIN_LOG_LEVEL": "3"}}}}
```

### Other CLIs

- `api_keys_cli`: checks provider keys through free metadata endpoints; `--live`
  sends one tiny completion per provider (costs money, opt-in).
- `llm_benchmark_cli`, `rag_benchmark_cli`, `agent_benchmark_cli`,
  `benchmark_overview_cli`: benchmarks with HTML and Markdown reports
  (reports under `doc/report/benchmarks/`).
- `scripts/night_run/`: the unattended night runs; one result file per task in
  `scripts/night_run/results/`.

## Architecture

```text
ai_platform/
├── code/
│   ├── common/      # adapters and shared components (ml, llm, rag, vectordb, framework, ...)
│   ├── backend/     # service_layer (ai_algorithms, macro) and ui_layer (cli, mcp, rest, web)
│   └── frontend/    # frontend channels (may not import backend)
├── test/            # test suites
├── doc/             # architecture, reports, VERIFIED.md
└── scripts/         # benchmarks, demos, night run
```

See [ARCHITECTURE.md](doc/arch/ARCHITECTURE.md) and
[DEPENDENCY_RULES.md](doc/arch/DEPENDENCY_RULES.md). The adapter registries
(`ml_registry`, `llm_registry`, ...) start empty: adapters are not registered
automatically, import the adapter class or register it yourself, e.g.
`get_registry().register("pytorch", PyTorchAdapter)` from `ai_platform.common.ml.ml_registry`.

## Testing

```bash
# all of it (hyphens in test directory names need --import-mode=importlib)
OMP_NUM_THREADS=2 TF_CPP_MIN_LOG_LEVEL=3 pytest --import-mode=importlib -q -n 8 test/

# unit tests of adapters, no servers needed
pytest --import-mode=importlib test/basic-structural/

# architecture rule (layer imports)
pytest --import-mode=importlib test/basic-structural/white-box/architecture_rule/

# live tests: skip by themselves when the model, library or server is missing
pytest --import-mode=importlib test/functional/integration_test/

# environment checks (standalone scripts, one process each)
python test/non-functional/compatibility_test/environment/run_env_checks.py

# static checks of ai_algorithms (findings are listed in TODO.md)
make lint-ruff typecheck-ty typecheck-pyrefly
```

Servers used by the live tests (Qdrant, Weaviate, Milvus, pgvector, Chroma, n8n,
Langfuse) run in Docker as `aip-<name>` and are removed after each run; the
`docker run` commands are in the night-run result files. Ollama must be running
for the LLM live tests.

## Regenerating the verification matrix

`python scripts/build_verified.py` rewrites `doc/VERIFIED.md` and
`doc/VERIFIED.html` from the rows in that script. Edit the rows when a night run
or a test changes what is known.

## Contributing

1. Follow add-only evolution and respect layer boundaries.
2. Add tests for new features; a live test must skip when its dependency is absent.
3. Pylint 10.00/10 for new Python files, docstrings on every function.
4. Update the module README and the rows of `scripts/build_verified.py`.

## License

See [LICENSE](LICENSE).
