# Verification matrix

Built by `scripts/build_verified.py` from the night-run result files
(`scripts/night_run/results/`) and the tests. `unknown` means no source says
either way. Venv `.venv.ai313` is the isolated venv, `.venv.ai-free` the one
without the Back-End pins; see `PYTHON_VERSIONS.md`.

- verified live: a real library, model or server was used in a test or run
- fakes only: stand-in objects or in-process fake servers
- not verified / not working: not installed, no key, or known to fail
- unknown: not established

Rows: verified live 54, fakes only 8, not verified / not working 6, unknown 13.


## ML adapters

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| scikit-learn, XGBoost, LightGBM, CatBoost, PyTorch, TensorFlow, Keras, JAX | verified live | 2026-12-14 | .venv.ai313 | test/functional/integration_test/test_ml_adapters.py, real libraries, 50 random rows; run again for this document (83 passed, 1 skipped together with other adapter tests) |
| MXNet | not verified / not working | 2026-12-14 | .venv.ai313 | mxnet is not installed, the test is skipped |

## LLM adapters

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| Ollama, LocalAI (local servers) | verified live | see note | .venv.ai313 | test_llm_local_live.py; per code/common/llm/README.md. Not re-run for this document; a LocalAI test was reported skipped in night run 04 |
| LiteLLM gateway (Ollama model) | verified live | 2026-12-13 | .venv.ai313 | night run 04, live test with qwen2.5:0.5b |
| structured_output (Instructor) and PydanticAI adapter | verified live | 2026-12-13 | .venv.ai313 | night run 04, Ollama qwen2.5:3b; instructor installed with --no-deps (jiter pin), pip check complains |
| Cohere | verified live | 2026-12-14 | .venv.ai313 | night run 26: one live completion through api_keys_cli (not through CohereAdapter); adapter itself fakes only |
| Google Gemini | verified live | 2026-12-14 | .venv.ai313 | night run 26: raw HTTP, model gemini-3.5-flash-lite answered 200 (empty text, max_tokens 3). GoogleAdapter class not run live |
| OpenAI, Anthropic, DeepSeek, Mistral | fakes only | 2026-12-14 | .venv.ai313 | night run 26: key valid but the live call failed on billing (no credits or subscription); fake-server tests only |
| xAI Grok | fakes only | 2026-12-14 | .venv.ai313 | key is not a valid xAI key (night run 26); fakes only |
| Qwen (DashScope), Together AI, Azure OpenAI | fakes only | 2026-12-14 | .venv.ai313 | no account or key (skipped by Greg); fakes only |
| Hugging Face router, Replicate, AWS Bedrock, Phi | fakes only | 2026-12-14 | .venv.ai313 | fake server / fake client only (test_llm_hosted_adapters.py). HF and Replicate keys pass the metadata check, no completion was run |

## AI frameworks

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| LangChain, LangGraph, OpenAI Agents SDK, Google ADK, PydanticAI | verified live | 2026-12-14 | .venv.ai313 | night runs 06 and 29, Ollama; tool calling with llama3.1:8b, qwen3:4b-instruct, qwen2.5:3b: tool called and answer correct in every run (two simple tools) |
| CrewAI, langchain-openai (ChatOpenAI) | verified live | 2026-12-14 | .venv.ai-free | night runs 21 and 29; they do not install in .venv.ai313 (Back-End pins) |
| Haystack (framework adapter) 3.2.0, Griptape 1.14.0, Outlines 1.3.3 | verified live | 2026-12-14 | .venv.ai313 | night run 36, Ollama qwen2.5:3b through the OpenAI-compatible endpoint (Outlines through the ollama client) |
| AutoGen 0.7.5, Semantic Kernel 1.48.0, Langroid 0.71.1 | verified live | 2026-12-14 | .venv.ai-free | night run 36, Ollama qwen2.5:3b; they do not install in .venv.ai313 (Back-End pins: protobuf, mcp, faker) |
| AutoGPT | unknown | - | - | adapter is a deliberate NotImplementedError; PyPI autogpt is an unrelated 0.0.1 placeholder |
| GradientJ, LangDock, Akka | unknown | - | - | no night-run result mentions them |

## RAG

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| native, Haystack, LlamaIndex, LangChain, DSPy, LightRAG | verified live | 2026-12-13 | .venv.ai313 | night run 08, Ollama bge-m3, 12 documents and 16 queries; reports in doc/report/benchmarks/2026-12-13/ |
| txtai | verified live | 2026-12-13 | .venv.ai313 | night run 08, with its own MiniLM model (cannot call Ollama) |
| Embedchain | unknown | - | - | night run 36: 0.1.128 resolves only in .venv.ai-free and would downgrade langchain, openai, pydantic there; not installed |
| Canopy, Verba | unknown | - | - | night run 36: canopy-sdk does not resolve or build, goldenverba has no release for Python 3.13; adapters are NotImplementedError |
| RAGFlow | unknown | - | - | no night-run result mentions it |

## Vector databases

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| Chroma (memory and server), FAISS, Qdrant, Weaviate, Milvus, PGVector | verified live | 2026-12-13 | .venv.ai313 | night runs 07 and 16: Docker servers, test_vectordb_live.py, 7 passed; Qdrant server v1.16.2; Milvus 3.x needs DEPLOY_MODE=STANDALONE |
| Pinecone | not verified / not working | 2026-12-14 | .venv.ai313 | never run live (no key in night run 07; the key now passes the metadata check, no adapter run) |
| Lantern, Elasticsearch, OpenSearch, LanceDB, SQLite, txtai (vector store) | unknown | - | .venv.ai313 | not run live; no where/delete (night run 07). Unit tests exist, their depth was not checked here |

## Evaluation

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| DeepEval, RAGAS (with Ollama judge) | verified live | 2026-12-14 | .venv.ai313 | night runs 09 and 30; test_eval_live.py asserts ordering only (a 4B judge is noisy) |
| MLflow, Evidently | verified live | 2026-12-13 | .venv.ai313 | night run 09, real runs (sqlite store, K-S drift report) |
| Langfuse | verified live | 2026-12-13 | .venv.ai313 | night run 22: against a self-hosted v3 server in Docker; v4 server not tested; Langfuse Cloud read test is skipped (v1 read API removed) |
| LangSmith, HumanLoop, HF Evaluate, TensorBoard, TruLens, W&B, Mirascope | unknown | - | - | covered by test_evaluation_adapters.py; whether live or fakes was not checked for this document. LangSmith key passes the metadata check |

## Low-code

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| n8n | verified live | 2026-12-13 | .venv.ai313 | night run 17: Docker n8n, webhook workflow round trip |
| Flowise, Langflow, AgentGPT, Rivet, SuperAGI | fakes only | - | .venv.ai313 | test_lowcode_adapters.py, fake server |

## Data engines

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| pandas, Polars, Dask, DuckDB, Ibis, PySpark | verified live | 2026-12-13 | .venv.ai313 | night run 10, test_df_engines.py, same operations on all; ibis needs duckdb<2 |
| R and Julia data frame adapters | not verified / not working | - | - | not touched or tested (night run 10) |
| Prefect flow adapter | verified live | 2026-12-13 | .venv.ai313 | night run 18: Prefect 1.4.1 (legacy), local run; Prefect 3 impossible under the pins |
| Prefect flow adapter, Prefect 3.9.8 | verified live | 2026-12-14 | .venv.ai-free | night run 45: same adapter branches on the version, same 5 tests pass in both venvs |

## AutoML

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| TabPFN v2 backend (classification, regression) | verified live | 2026-12-14 | .venv.ai-free | night run 45: CPU torch, v2 weights 29 + 44 MB; refuses n > 10000 |

## Supervised

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| smac_search (SMAC3 2.4.1) | verified live | 2026-12-14 | .venv.ai-free | night run 45: SVM, 10 trials |

## Serving

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| BentoML 1.4.40 service (SVM classifier) | verified live | 2026-12-14 | .venv.ai-free | night run 45: served on 127.0.0.1, called over HTTP, stopped |

## Data engines

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| Ray adapter (map, grid sweep, Ray Tune sweep) | verified live | 2026-12-14 | .venv.ai313 | night run 46: local Ray 2.61.0 in a subprocess, 4 CPUs, no dashboard |
| Data quality checker (pandas), text web (extract_text) | verified live | 2026-12-13 | .venv.ai313 | night run 18, offline tests; fetch_text was not run against a real site |

## Visualization

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| Altair, Bokeh, Matplotlib, Seaborn, Vega-Lite, Chart.js, D3 (html/png/svg as declared) | verified live | 2026-12-13 | .venv.ai313 | night run 14, every declared format written for line, bar, scatter, hist |
| Plotly | verified live | 2026-12-13 | .venv.ai313 | html works; png/svg need kaleido (not installed) |
| ggplot2 (R) | not verified / not working | 2026-12-13 | - | needs Rscript, not installed |
| plotnine, pyecharts, folium, great_tables | verified live | 2026-12-13 | .venv.ai313 | night run 16, render to tmp_path; great_tables PNG via Playwright Chromium (night run 23) |
| datapane (report page, .html) | verified live | 2026-12-14 | .venv.ai311 | night run 39, file content checked; the page loads its JS from datapane-cdn.com, rendering not checked |
| Matplotlib PGF, PGFPlots .tex | verified live | 2026-12-13 | .venv.ai313 | night run 23: TinyTeX in ~/.TinyTeX, lualatex compile in a pytest test |
| Grafana, Metabase, Superset, Power BI, Tableau | fakes only | - | .venv.ai313 | test_dashboard_adapters.py, in-process fake servers; none was available live |

## LaTeX tools

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| Asymptote, MetaPost | not verified / not working | 2026-12-13 | - | asy and mpost are not installed |
| TikZ, PGF, PGFPlots, CircuiTikZ adapters in code/common/latex | unknown | - | - | they find tools on PATH only; TinyTeX is not on PATH by default; no run recorded |

## Prompt tools

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| Jinja2, LangChain prompts, Priompt, Guidance, LMQL, PromptLayer | unknown | - | .venv.ai313 | test_prompt_adapters.py passes (run for this document); which libraries are real was not checked |

## Protocols

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| MCP, ACP, A2A adapters | unknown | - | .venv.ai313 | test_protocol_adapters.py passes (run for this document); no night run exercised a real peer |

## Tools

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| ImageMagick, GIMP, Inkscape, Dia, FFmpeg, VLC, VirtualDub, MATLAB, Octave, Mathematica, SageMath, Mathcad, SVG libraries | unknown | - | .venv.ai313 | test_tool_adapters.py passes (run for this document); desktop programs are mostly not installed, the depth of the test was not checked |

## Speech

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| reference-tts, template-stt, cascade | verified live | 2026-12-14 | .venv.ai313 | test_speech_adapters.py and test_speech_sts.py pass (offline baseline, no extra packages) |
| eSpeak, Piper, Festival, pyttsx3, Kokoro, Coqui, Silero, Edge, gTTS, Whisper, faster-whisper, whisper.cpp, Vosk, Wav2Vec2, NeMo, OpenAI Realtime, Gemini Live, Moshi | not verified / not working | - | - | raise a clear error until the tool, weights or transport is configured (code/common/speech/README.md) |

## ai_algorithms

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| OCR (Tesseract), translate (Marian pl-en), zero-shot (MiniLM), keywords (yake, keybert), analyze (spaCy pl, Morfeusz) | verified live | 2026-12-13 | .venv.ai313 | night runs 02, 16: test_mcp_tools_models.py and test_ai_algorithms_models.py, real cached models |
| Polish TrOCR (htr_model=polish) | verified live | 2026-12-14 | .venv.ai313 | night run 28: emits Polish letters, but only on printed lines (reads them poorly); no real handwriting tested |
| Polish NLI (mDeBERTa) | verified live | 2026-12-14 | .venv.ai313 | night run 28: 20/20 against 16/20 for the default on 20 sentences; since run 47 it is the default of method=nli |
| Zero-shot NLI on ONNX (int8 and fp32), zero-shot by LLM (Ollama qwen3:4b-instruct) | verified live | 2026-12-14 | .venv.ai313 | night run 47: int8 19/20 (0.10 s/sentence), fp32 20/20 (0.15 s) against torch 20/20 (1.6 s); LLM 20/20; one 20-sentence set; run 50: other int8 variants (per-channel, MatMul-only, static QDQ) 7 to 18/20, none better than default int8; fp32 recommended |
| Supervised, model selection, perceptron, algorithms (greedy, knapsack, LCS, Viterbi) | verified live | 2026-12-13 | .venv.ai313 | unit tests with real data (test_supervised_and_model_selection.py, test_concepts.py) |
| CNN (torch, Lightning), RNN, SimCLR, fastai tabular | verified live | 2026-12-13 | .venv.ai313 | night runs 15 and 20, digits and wine data |
| CLIP | verified live | 2026-12-13 | .venv.ai313 | night run 15: synthetic colour images only, no real photos |
| AutoML: FLAML, MLJAR, H2O, sklearn fallback | verified live | 2026-12-14 | .venv.ai313 | night runs 13 and 24; H2O in its own subprocess |
| AutoML: AutoGluon | verified live | 2026-12-13 | .venv.ai-free | night run 21 |
| AutoML: PyCaret | verified live | 2026-12-14 | .venv.ai311 | night run 39, Python 3.11, classification and regression in test_py311_venv_live.py |
| AutoML: auto-sklearn | verified live | 2026-12-14 | .venv.ai39 | night run 44, Python 3.9, classification and regression in test_py39_venv_live.py |
| Polyglot: language detection, sentences, words | verified live | 2026-12-14 | .venv.ai39 | night run 44; NER, transliteration and morphology unverified: model server returns 403 |
| AllenNLP text classifier (toy training) | verified live | 2026-12-14 | .venv.ai39 | night run 44, allennlp 2.10 core, no pretrained models |
| explainable_ai (SHAP, LIME, PC, SCM) | verified live | 2026-12-14 | .venv.ai313 | night run 25, three defects fixed with tests |
| Documents (MarkItDown), PII (Presidio, Polish recognizers), corpora, English sentiment | verified live | 2026-12-13 | .venv.ai313 | night runs 05 and 12; SJP odmiany are raw lines; clarin-pl polemo2-official not run |
| Ontology (owlready2, HermiT), SHACL, Oxigraph, LinkML, Wikimedia | verified live | 2026-12-14 | .venv.ai313 | night runs 11 and 30; Pellet, remote IRIs and persistent Oxigraph not tested |
| Diachrony (Procrustes, G2) | verified live | 2026-12-14 | .venv.ai313 | night runs 31 and 37: synthetic test, demo on 13 Wolne Lektury books, spelling rules, lemmas and 5-seed stability (top-30 overlap 0.50 to 0.61, only the top 3 to 5 reproducible); bootstrap, more slices and genre control open |
| Static checks (ruff, ty, pyrefly) | verified live | 2026-12-14 | .venv.ai313 | night run 33: ruff 17 to 0, ty 39 to 0, pyrefly 1 to 0 on ai_algorithms; Optional attributes are ignored, not yet narrowed |
| Anomaly detection, time series, computer vision, data mining, reinforcement, generative, evolutionary, unsupervised | unknown | - | .venv.ai313 | test_ai_algorithms_extensions.py exists; not checked module by module for this document |

## NLP providers

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| spaCy provider (pl, en) | verified live | 2026-12-14 | .venv.ai313 | night run 27: real pl_core_news and en_core_web models through the conformance checks |
| Stanza provider | unknown | - | .venv.ai313 | tests use fake pipelines (night run 27); diachrony is not wired to any provider |

## Interfaces

| Item | Status | Date | Venv | Evidence and limits |
|---|---|---|---|---|
| ai_algorithms CLI | verified live | 2026-12-13 | .venv.ai313 | night run 02, one integration test per command |
| MCP server | verified live | 2026-12-13 | .venv.ai313 | night runs 03 and 16: stdio handshake, in-memory client, all tools with real models; NOT registered in a real kiro-cli session |
| CLI, MCP, REST wiring of algorithms, perceptron, RNN, CLIP, SimCLR, PII, documents; REST X-API-Key; LiteLLM provider | fakes only | 2026-12-14 | .venv.ai313 | night run 34: tests with fakes or tiny real inputs; no real kiro-cli session, CLIP model, PDF or HTTP client; LiteLLM against a stand-in completion only |
| REST API | verified live | 2026-12-13 | .venv.ai313 | night run 19: TestClient plus a live test per endpoint |
| Streamlit app | verified live | 2026-12-13 | .venv.ai313 | night run 14: AppTest offline; the OCR upload page was not driven with a real image |
| Browser chat with algorithm tools | fakes only | 2026-12-13 | .venv.ai313 | night run 02: wiring and path confinement tested; no run with a real model-driven agent |
