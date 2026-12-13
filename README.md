# AI Platform

All-purpose general and broad AI Platform with Traditional and Modern AI, NLP, OCR, ML, DL, LLM, GenAI, AI Agents.

## Overview

Package ai-platform is a modular, extensible AI/DS/ML platform designed for:

- Rapid development of AI solutions
- Support for Traditional AI and Modern AI (including Generative AI)
- Maximum architectural rigor with good skeleton prepared
- Technology agnosticism
- Long-term scalability

## Principles

- Add-only evolution
- Strong layer boundaries
- Plugin-based extensibility
- Multi-language support

## Quick Start

```bash
# Install core
pip install -e .

# Install ML frameworks
make install-ml

# Install LLM support
pip install -e ".[llm]"

# Run examples
python -m ai_platform.common.example.ml_example
```

## Features

### 🤖 Machine Learning (8 Frameworks)

**Supported:** scikit-learn, XGBoost, LightGBM, CatBoost, PyTorch, TensorFlow, Keras, JAX

```python
from ai_platform.common.ml.pytorch_adapter import PyTorchAdapter
import numpy as np

# Generate data
X = np.random.randn(100, 10)
y = (X[:, 0] + X[:, 1] > 0).astype(float)

# Train model
adapter = PyTorchAdapter()
adapter.initialize({"layers": [10, 16, 1]})
result = adapter.train({"X": X, "y": y}, epochs=10)
predictions = adapter.predict(X[:5])
adapter.shutdown()
```

**Examples:** `python -m ai_platform.common.example.ml_example`

### 🧠 Large Language Models (17 Adapters)

**Supported:** local OpenAI-compatible servers (LocalAI, Ollama, vLLM, llama.cpp), OpenAI, Azure OpenAI, Anthropic, Google Gemini, Cohere, Mistral, DeepSeek, xAI Grok, Together AI, Qwen (DashScope), Hugging Face, Replicate, AWS Bedrock, Phi.
Every adapter sends real requests; details and verification status: `code/common/llm/README.md`.

```python
from ai_platform.common.llm.localai_adapter import LocalAIAdapter

llm = LocalAIAdapter()
llm.initialize({"base_url": "http://127.0.0.1:8081", "model": "bielik-15b-localai",
                "temperature": 0, "max_tokens": 256})
result = llm.chat_completion([{"role": "user", "content": "Ile wynosi 17 razy 23?"}])
print(result.text, result.finish_reason)
llm.shutdown()
```

**Examples:** `python -m ai_platform.common.example.llm_example`

### 📏 LLM Benchmark

Task sets (`backend/domain_layer/business_logic/llm_benchmark/`), runner and
answer screening (`backend/service_layer/macro/llm_benchmark/`,
`common/evaluation/answer_screening.py`), command line:

```bash
python -m ai_platform.backend.ui_layer.cli.llm_benchmark_cli list
python -m ai_platform.backend.ui_layer.cli.llm_benchmark_cli run --provider localai \
    --base-url http://127.0.0.1:8081 --models qwen25-05b-localai bielik-15b-localai --screen
python -m ai_platform.backend.ui_layer.cli.llm_benchmark_cli screen results/<report>.json
```

Screening is a rule-based pre-assessment (`is_final_judgement: false`), not a verdict.
`report` writes HTML and Markdown comparison tables; `merge` combines runs made
with identical settings. Task sets: `bilingual_reasoning` (v3, 16 tasks, default)
and `bilingual_reasoning@2` (4 tasks).

### 🔎 Retrieval Benchmark

Compares embedders on a small bilingual corpus (hit@k, MRR, recall, per query
direction such as pl->en):

```bash
python -m ai_platform.backend.ui_layer.cli.rag_benchmark_cli run \
    --embedders hashing ollama:nomic-embed-text ollama:bge-m3 \
    --output results/retrieval.json        # also writes .html and .md
```

For Polish or cross-lingual RAG use a multilingual embedder (e.g. `bge-m3`);
English-centric embedders and the lexical `hashing` embedder fail across languages.

### 📚 RAG (Retrieval-Augmented Generation) (8 Stacks)

**Supported:** LlamaIndex, LangChain, Haystack, Verba, RAGFlow, Canopy, Embedchain, txtai

```python
from ai_platform.common.rag.llamaindex_adapter import LlamaIndexAdapter

rag = LlamaIndexAdapter()
rag.initialize({"index_type": "vector"})
rag.ingest([{"text": "AI Platform documentation..."}])
result = rag.query("What is AI Platform?")
print(result["answer"])
rag.shutdown()
```

**Examples:** `python -m ai_platform.common.example.rag_example`

### 🗄️ Vector Databases (13 Databases)

**Supported:** Pinecone, Weaviate, Qdrant, ChromaDB, Milvus, FAISS, LanceDB, Elasticsearch, OpenSearch, PGVector, SQLite-VSS, Lantern, txtai

```python
from ai_platform.common.vectordb.pinecone_adapter import PineconeAdapter

db = PineconeAdapter()
db.connect({"api_key": "your-key", "environment": "us-west1"})
db.insert([[0.1, 0.2, 0.3]], [{"id": "doc1"}])
results = db.search([0.1, 0.2, 0.3], top_k=5)
db.disconnect()
```

**Examples:** `python -m ai_platform.common.example.vectordb_example`

### 🎨 Visualization (10 Libraries)

**Supported:** Matplotlib, Plotly, Seaborn, Bokeh, Altair, plotnine, pyecharts, folium, great_tables, D3.js, Chart.js, Vega-Lite, ggplot2 (R), Grafana, Tableau, Power BI, Superset, Metabase

```python
from ai_platform.common.visualization.plotly_adapter import PlotlyAdapter

viz = PlotlyAdapter()
viz.initialize({})
viz.create_chart({"x": [1, 2, 3], "y": [4, 5, 6]}, chart_type="line")
viz.shutdown()
```

**Examples:** `python -m ai_platform.common.example.visualization_example`

### 🔧 AI Frameworks (13 Frameworks)

**Supported:** LangChain, LangGraph, AutoGen, CrewAI, Haystack, Semantic Kernel, Griptape, AutoGPT, Langroid, Outlines, GradientJ, LangDock, Akka

```python
from ai_platform.common.framework.langchain_adapter import LangChainAdapter

framework = LangChainAdapter()
framework.initialize({"chain_type": "sequential"})
result = framework.execute({"task": "analyze sentiment"})
framework.shutdown()
```

**Examples:** `python -m ai_platform.common.example.framework_example`

### 📝 Prompt Engineering (5 Tools)

**Supported:** Guidance, LMQL, Priompt, LangChain Prompts, PromptLayer

```python
from ai_platform.common.prompt.guidance_adapter import GuidanceAdapter

prompt = GuidanceAdapter()
prompt.initialize({})
result = prompt.render("Hello {{name}}", {"name": "World"})
prompt.shutdown()
```

**Examples:** `python -m ai_platform.common.example.prompt_example`

### 🔌 AI Protocols (3 Protocols)

**Supported:** MCP (Model Context Protocol), ACP, A2A

```python
from ai_platform.common.protocol.mcp_adapter import MCPAdapter

protocol = MCPAdapter()
protocol.connect({"endpoint": "localhost:8080"})
response = protocol.send({"action": "query", "data": "..."})
protocol.disconnect()
```

**Examples:** `python -m ai_platform.common.example.protocol_example`

### 📊 Evaluation Tools (10 Tools)

**Supported:** DeepEval, MLflow, LangSmith, Trulens, HumanLoop, HF Evaluate, TensorBoard, RAGAS, WandB, MiraScope

```python
from ai_platform.common.evaluation.deepeval_adapter import DeepEvalAdapter

evaluator = DeepEvalAdapter()
evaluator.initialize({})
metrics = evaluator.evaluate(predictions, references)
print(metrics)
evaluator.shutdown()
```

**Examples:** `python -m ai_platform.common.example.evaluation_example`

### 🎯 Low-Code/No-Code (6 Platforms)

**Supported:** Flowise, Langflow, n8n, AgentGPT, Rivet, SuperAGI

```python
from ai_platform.common.lowcode.flowise_adapter import FlowiseAdapter

platform = FlowiseAdapter()
platform.connect({"url": "http://localhost:3000"})
workflow_id = platform.deploy_workflow({"name": "my_flow"})
result = platform.execute_workflow(workflow_id, {"input": "data"})
platform.disconnect()
```

**Examples:** `python -m ai_platform.common.example.lowcode_example`

### 📄 Document Processing

#### YAML Processing Tool

Integrated YAML uncommenting functionality for DevOps and configuration management:

```python
from ai_platform.common.tool.yaml_uncommenter import YAMLUncommenter

uncommenter = YAMLUncommenter()
success = uncommenter.process(
    input_path="template.yaml",
    output_path="result.yaml",
    system_size="standard-system"
)
```

#### Engine Interface

```python
from ai_platform.common.engine.yaml_processing_engine import YAMLProcessingEngine

engine = YAMLProcessingEngine()
result = engine.process_template(
    input_path="template.yaml",
    output_path="result.yaml",
    mrcf_path="config.json",
    helm_path="charts/",
    system_size="large-system"
)
```

#### CLI Usage

```bash
python code/common/tool/yaml_cli.py input.yaml output.yaml --flavor standard-system --helm charts/
```

#### JSON Schema Processing

```python
from ai_platform.common.engine.jsonschema_processing_engine import JSONSchemaProcessingEngine

engine = JSONSchemaProcessingEngine()
result = engine.process_schema("schema.json", "output.json")
```

**Examples:**

- `python -m ai_platform.common.example.yaml_processing_example`
- `python -m ai_platform.common.example.jsonschema_processing_example`

### 🗣️ Speech (TTS, STT, STS)

Several stacks behind one contract, so the engine can be swapped.
Offline baseline (no extra packages): formant `reference-tts`, closed-set
`template-stt`, and `cascade` (STT, then a text function, then TTS).
The text function can be an LLM adapter via `llm_reply_transform` without
the speech package importing `common.llm`. Cloud and neural stacks
(eSpeak, Piper, Festival, pyttsx3, Kokoro, Coqui, Silero, Edge, gTTS,
OpenAI-compatible audio, Whisper, faster-whisper, whisper.cpp, Vosk,
Wav2Vec2, NeMo, SpeechRecognition, OpenAI Realtime, Gemini Live, Moshi)
raise a clear error until their tool, weights or transport is configured.
They do not invent a waveform or a transcript. Details:
[code/common/speech/README.md](code/common/speech/README.md),
[doc/arch/SPEECH.md](doc/arch/SPEECH.md).

```bash
python -m ai_platform.common.example.speech_example
python -m ai_platform.backend.ui_layer.cli.speech_cli list
python -m ai_platform.backend.ui_layer.cli.speech_cli tts --text "cześć" --output out.wav
python -m ai_platform.backend.ui_layer.cli.speech_cli compare --text "aaa" --bootstrap-template
```

### 🖼️ Image Tools (4 Tools)

**Supported:** ImageMagick, GIMP, Inkscape, Dia

### 🎬 Video Tools (3 Tools)

**Supported:** FFmpeg, VLC, VirtualDub

### 📐 Scientific Tools (5 Tools)

**Supported:** MATLAB, Octave, Mathematica, SageMath, Mathcad

### 📊 LaTeX Graphics (6 Libraries)

**Supported:** TikZ, PGF, PGFPlots, CircuiTikZ, Asymptote, MetaPost (adapters in `code/common/latex/`;
compiling needs TeX on PATH, and only the TeX-free parts work without it).
Matplotlib charts as `.pgf`/`.pdf` and PGFPlots `.tex`: `code/common/visualization/pgf_matplotlib_adapter.py`;
tables as LaTeX: `great_tables_adapter.py`. TeX was installed in user space (TinyTeX, `~/.TinyTeX`);
add `~/.TinyTeX/bin/x86_64-linux` to PATH for the `latex` adapters (the pgf adapter finds it itself).
Asymptote and MetaPost are not installed here, so those two adapters are untested end to end.

### 🎨 SVG Tools (5 Libraries)

**Supported:** Inkscape, SVG.js, Snap.svg, Raphaël, svgwrite

### 🧮 AI algorithms

Modules under `code/backend/service_layer/ai_algorithms/`. Heavy libraries
(torch, TensorFlow, transformers, pgmpy, shap, ...) are imported on first use,
so `import ai_platform.backend.service_layer.ai_algorithms` stays cheap and a
missing library disables only the methods that need it.

- `supervised` - SVM, kNN, naive Bayes, SGD, RVM, plus model selection (cross-validation, grid and Optuna search)
- `unsupervised` - clustering, PCA, ICA, SVD, autoencoder (DL), LLE, t-SNE, UMAP
- `text` - zero-shot, few-shot, translation, text mining, linguistic analysis
- `ocr`, `generative` (diffusion), `evolutionary` (genetic algorithm)
- `deep_learning` - CNN, transfer learning, LoRA fine-tuning
- `knowledge` - knowledge base and graph, `reinforcement`, `data_mining`
- `anomaly_detection` - scikit-learn detectors, change points and PyOD
- also `time_series`, `computer_vision`, `explainable_ai`

```python
from ai_platform.backend.service_layer.ai_algorithms import SupervisedLearning
import numpy as np
X = np.random.randn(100, 4); y = (X[:, 0] > 0).astype(int)
print(SupervisedLearning().svm(X, y).train_score)
```

**Tests:**

```bash
pytest --import-mode=importlib -q test/basic-structural/static/basic_unit_test/backend/test_ai_algorithms_extensions.py \
    test/basic-structural/static/basic_unit_test/backend/test_ai_algorithms_optional_imports.py \
    test/basic-structural/static/basic_unit_test/backend/test_supervised_and_model_selection.py
# model-dependent, skipped when the model is not cached
pytest --import-mode=importlib -q test/functional/integration_test/test_ai_algorithms_models.py
```

## MCP server (ai_algorithms)

`ai_algorithms_mcp_server` exposes `ocr`, `translate`, `zero_shot`, `keywords`,
`analyze`, `kg_query` and `available_methods` as MCP tools over stdio (FastMCP,
`pip install fastmcp`). It uses the same functions as the CLI. A missing model
or library comes back as a tool error, not a crash.

```bash
python -m ai_platform.backend.ui_layer.mcp.ai_algorithms_mcp_server
```

Register it in kiro-cli (`~/.kiro/settings/mcp.json`) or Claude Desktop
(`claude_desktop_config.json`), with the venv's Python:

```json
{
  "mcpServers": {
    "ai-algorithms": {
      "command": "/home/estagrz/repo/.venv.ai313/bin/python",
      "args": ["-m", "ai_platform.backend.ui_layer.mcp.ai_algorithms_mcp_server"],
      "env": {"OMP_NUM_THREADS": "2", "TF_CPP_MIN_LOG_LEVEL": "3"}
    }
  }
}
```

Test (in-memory client, no network):
`pytest --import-mode=importlib test/basic-structural/static/basic_unit_test/backend/test_ai_algorithms_mcp_server.py`

## REST API (ai_algorithms)

`ai_algorithms_api_server` serves the same operations as the CLI over HTTP
(FastAPI): `POST /ocr` (image upload), `/translate`, `/zero-shot`, `/keywords`,
`/analyze`, `POST /kg-query` (Turtle upload), `GET /methods`; OpenAPI docs at `/docs`.
**There is no authentication**: it binds to 127.0.0.1 by default, do not expose it.

```bash
python -m ai_platform.backend.ui_layer.rest.ai_algorithms_api_server --port 8800
curl -s localhost:8800/keywords -H 'content-type: application/json' \
     -d '{"text": "Bank centralny podniósł stopy.", "language": "pl", "top_n": 3}'
```

Tests: `test_ai_algorithms_api_server.py` (TestClient, offline) and
`test/functional/integration_test/test_ai_algorithms_api_server_live.py`
(skipped when the model is not cached).

## Streamlit app

Pages for OCR (image upload), translation, zero-shot, keywords, linguistic
analysis and charts, on the same functions as the CLI:

```bash
streamlit run code/backend/ui_layer/web/streamlit_app/ai_algorithms_app.py
```

Local use only, no authentication: do not expose it beyond localhost.
It lives under `backend/ui_layer/web` (not `frontend`) because the frontend may
not import the backend. Test: `test_streamlit_app.py` (streamlit.testing, offline).

## Browser chat

Local chat with streaming, documents (RAG) and tools:
`python3 -m ai_platform.backend.ui_layer.web.chat_server`, then open
http://127.0.0.1:8765/ - see
[code/frontend/channel/web/chat/README.md](code/frontend/channel/web/chat/README.md).
Local only, no authentication.

## Format processing tools

YAML template uncommenting, JSON Schema reordering and validation, YANG
conversion, Excel extraction and JSON/YAML conversion, with their CLIs and
orchestrators: see [doc/FORMAT_PROCESSING.md](doc/FORMAT_PROCESSING.md)
(merged from the former `README_*integration*.md` files).

## Architecture

```text
ai_platform/
├── code/
│   ├── common/          # Shared components
│   │   ├── ml/          # ML adapters
│   │   ├── llm/         # LLM adapters
│   │   ├── rag/         # RAG adapters
│   │   ├── vectordb/    # Vector DB adapters
│   │   ├── framework/   # AI framework adapters
│   │   ├── evaluation/  # Evaluation tools
│   │   ├── engine/      # Processing engines
│   │   └── example/     # Usage examples
│   ├── backend/         # Backend services
│   └── frontend/        # Frontend channels
├── test/                # Test suites
├── doc/                 # Documentation
└── data/                # Data files
```

See [Architecture](doc/arch/ARCHITECTURE.md) and [Dependency Rules](doc/arch/DEPENDENCY_RULES.md) for details.

## Installation

```bash
# Core installation
pip install -e .

# Install all ML frameworks
make install-ml

# Install LLM support
pip install -e ".[llm]"

# Install RAG components
pip install -e ".[rag,vectordb]"

# Install visualization
pip install -e ".[viz]"

# Install everything
make install-all
```

## Running Examples

```bash
# ML examples
python -m ai_platform.common.example.ml_example

# LLM examples
python -m ai_platform.common.example.llm_example

# RAG examples
python -m ai_platform.common.example.rag_example

# Framework examples
python -m ai_platform.common.example.framework_example

# All examples are in code/common/example/
```

## Testing

```bash
# Run all tests (--import-mode=importlib: test directories have hyphens)
pytest --import-mode=importlib test/

# Unit tests of adapters, screening and benchmark (no servers needed)
pytest --import-mode=importlib test/basic-structural/

# Speech adapters and the text-vs-speech cascade (no servers, no weights)
pytest --import-mode=importlib \
    test/basic-structural/static/basic_unit_test/common/test_speech_adapters.py \
    test/functional/integration_test/test_speech_sts.py

# Live tests: skipped automatically when LocalAI/Ollama are not running
pytest --import-mode=importlib test/functional/integration_test/test_llm_local_live.py \
    test/non-functional/performance_test/test_llm_benchmark_live.py

# Architecture rule (layer imports, doc/arch/DEPENDENCY_RULES.md)
pytest --import-mode=importlib test/basic-structural/white-box/architecture_rule/

# Environment checks (standalone scripts, one process each)
python test/non-functional/compatibility_test/environment/run_env_checks.py
```

## Registry Pattern

All adapters use a registry pattern for easy management:

```python
from ai_platform.common.ml.ml_registry import get_registry

registry = get_registry()
registry.register("pytorch", PyTorchAdapter)
registry.register("tensorflow", TensorFlowAdapter)

# List all registered
print(registry.list())

# Get adapter
ml = registry.get("pytorch")
```

## Contributing

1. Follow add-only evolution principle
2. Respect layer boundaries
3. Add tests for new features
4. Update documentation

## License

See [LICENSE](LICENSE) file.

## Documentation

- [Architecture](doc/arch/ARCHITECTURE.md)
- [Dependency Rules](doc/arch/DEPENDENCY_RULES.md)
- [Known Issues](KNOWN_ISSUES.md)
- [Installation Guide](INSTALL.md)

## Support

For issues and questions, please check:

- [Known Issues](KNOWN_ISSUES.md)
- [Examples](code/common/example/)
- [Tests](test/)
