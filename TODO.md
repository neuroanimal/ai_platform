# TODO

## Next, in this order (agreed 2026-12-12)

- **Free venv follow-ups** (night run 21): `pycaret`, `auto-sklearn`, `datapane` do not install on Python 3.13 (see `PYTHON_VERSIONS.md`); their `automl.py` backends (`pycaret`, `autosklearn`) are unverified: try a Python 3.10/3.11 venv. `test_automl.py::test_h2o_classification` fails (also without my changes, JVM/H2O), not investigated. `doc/AUTOML.md` mentioned in the old docstring does not exist.
- **Static-check findings in ai_algorithms** (night run 20, not fixed): `make lint-ruff` 21 (17 F401, 4 E722), `make typecheck-ty` 33, `make typecheck-pyrefly` 1 (`FeatureResult.__init__` unexpected keyword `metadata`).

### Decisions needed (Greg) - from the night-run reports, 2026-12-13
- **Prefect 3 and Soda Core** (night run 18): Prefect 3.x needs `fastapi>=0.139,<0.151` or `>=0.165`
  (BE pins 0.136.3) and early 3.0 needs `click<8.2`; `soda-core` is `ResolutionImpossible`. Prefect 1.4.1
  is installed instead (works locally, legacy). Move `PrefectFlowAdapter` to Prefect 3 in the free venv.
- **Second venv for packages that conflict with the Back-End pins** (`.venv.ai313` is
  constrained by the BE's `pip freeze`): `crewai` (json5), `langchain-openai`
  (langchain-core >= 1.9 vs 1.2.19), `autogluon.tabular`, `pycaret`, `auto-sklearn`
  (scikit-learn 1.8). Option: `~/repo/.venv.ai-free` without links and constraints,
  about 3-5 GB, used only by those adapters' tests.
- **Langfuse server**: its Docker stack needs ClickHouse, whose image did not pull at
  night (Docker Hub DNS). Retry in the day, or use Langfuse Cloud with a key.
- **API keys** (2026-12-14, `python -m ai_platform.backend.ui_layer.cli.api_keys_cli`, free
  metadata endpoints): OK - OpenAI, Anthropic, Gemini, DeepSeek, Mistral, Cohere, Replicate,
  HF, Pinecone, LangSmith (EU: needs `LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com`),
  Langfuse Cloud. FAIL - xAI (the `grok_` key from the "Cursor" option is not an xAI API key;
  `console.x.ai` keys start with `xai-` and need a card). Skipped by Greg: Qwen/DashScope
  (account verification impossible outside Mainland China), Together (15 USD prepay), Azure
  OpenAI (only a work account; do not mix work and private). Next: one live completion per
  OK provider - done 2026-12-14 ("Say OK", max_tokens 3): Cohere works; OpenAI, Anthropic,
  DeepSeek, Mistral fail on BILLING (no credits / subscription); Gemini 404 on every model
  although the key lists models (key type `AQ.`) - night task 26.
- **LaTeX chart library** from the 2026-12-12 list: matplotlib pgf/TikZ, great_tables
  or datapane (all tried in `neuroanimal.github.io/finance/inflation/code/`)?

0f. DONE 2026-12-13 (16_open_items): `plotnine_adapter.py`, `pyecharts_adapter.py`, `folium_adapter.py` (x = latitude, y = longitude, scatter only), `great_tables_adapter.py`; tests render to tmp_path. Still open: OCR upload page in AppTest, Plotly PNG (kaleido), ggplot2 (R). Original note: From 14_streamlit_viz: no adapters yet for plotnine, pyecharts, folium and great_tables (installed only); the OCR upload page is not covered by AppTest (file_uploader cannot be driven) and was not run against a real image; PNG export for Plotly needs kaleido (needs Chrome, not installed); ggplot2 needs R (absent).
0e. DONE 2026-12-14 (30_ontology_open_items): `knowledge/oxigraph_graph.py` (`OxigraphKnowledgeGraph`, same tests as rdflib), `knowledge/linkml_schema.py` (OWL, SHACL, Python, validate), Wikimedia retries, rate limiting and `wikidata_search`. Still open: Pellet and `infer_property_values` not exercised; `Ontology.load` of remote IRIs untested; Oxigraph `path=` (persistent RocksDB) not tested.
0d. DONE 2026-12-14 (30_ontology_open_items): `RAGASAdapter` accepts `ragas.metrics.collections` metrics (scored with `ascore` in one event loop); live test uses them, no deprecation warnings. `AspectCritic` has no equivalent in collections. Still open: the Langfuse adapter was never run against a real Langfuse server (the ClickHouse image did not pull).
0c. DONE 2026-12-13 (16_open_items): qdrant-client pinned `>=1.16.2,<1.17`, container `qdrant/qdrant:v1.16.2` (live test passes, no version warning); `DEPLOY_MODE=STANDALONE` for Milvus 3.x documented in test_vectordb_live.py. Still open: Lantern and the other adapters not run live. Original note: From 07_vector_dbs: Lantern (inherits PGVector) and the other adapters (Elasticsearch, OpenSearch, LanceDB, SQLite, txtai) have no `where`/`delete` and were not run live; Qdrant client 1.16.2 warns about server 1.20.3 (pin the container or the client); Weaviate/Milvus live runs used `latest` images (Milvus 3.x needs `DEPLOY_MODE=STANDALONE`).
0b. DONE 2026-12-13 (16_open_items): `test/functional/integration_test/test_mcp_tools_models.py` (all five tools, real models, 10 tests passed). Still open: registration in a real kiro-cli session. Original note: From 03_mcp_server: the MCP tools for ocr, translate, zero_shot, keywords and analyze are only wired, not called against real models in tests; add model-dependent tests in test/functional/integration_test/ (skip when the model is not cached). Also not tried: registration in a real kiro-cli session.
0a. DONE 2026-12-13 (16_open_items): `--model` for translate and zero-shot in CLI, `operations`, MCP tools (`--engine` already exists for ocr; zero-shot `--method` and translate `--backend` are their engine choice). Still open: chat-tool GUI test with a real agent run. Original note: From 02_cli_and_chat_tools: add `--engine`/`--model` options for zero-shot and translate model paths; a chat-tool GUI test with a real model-driven agent run was not done.

0. Found in 01_cleanup (explainable_ai, not fixed, not in scope):
   - `lime_explanation` crashes: LIME's `as_list()` returns strings like "-0.55 < a <= 0.33", not names or indices; use `as_map()`;
   - `build_scm` fails with pgmpy: `BayesianNetwork` is deprecated, use `DiscreteBayesianNetwork`;
   - `causal_discovery_pc` still emits a pgmpy FutureWarning (`pearsonr`) at run time.
1. Missing concepts from the 2026-12-12 list, each 1-3 h:
   - (z7) DONE 2026-12-13: `supervised/perceptron.py` (`RosenblattPerceptron`, `sklearn_perceptron`);
   - (z4) DONE 2026-12-13: `deep_learning/rnn.py` (`RNNClassifier`: rnn/gru/lstm, variable length);
   - (z) DONE 2026-12-13: `deep_learning/simclr.py` (`SimCLR`, `nt_xent_loss`; digits linear probe 0.93
     against 0.82 for an untrained encoder); open: bigger images, other augmentations;
   - (z6) DONE 2026-12-13: `deep_learning/clip.py` (`CLIPEncoder`: `classify`, `search`);
     open: tested only on synthetic colour images, not on real photos;
   - (o, r) DONE 2026-12-13: `algorithms/` (`greedy_forward_selection`, `knapsack_greedy`, `knapsack_dp`,
     `lcs`, `viterbi`); open: not wired into the CLI / MCP server;
   - (v) DONE 2026-12-13: `text/corpora.py` (`Corpus`, HF, Wikipedia, folder, SJP);
     open: plug `Corpus` into `TextMining` and the diachrony work, SJP odmiany parsing;
   - (z8) proprioception: only Gymnasium/MuJoCo body-state environments are close;
     probably out of scope.
2. Larger tasks: (spaCy provider done 2026-12-14, see below); (Polish TrOCR and Polish NLI
   done 2026-12-14, task 28); diachrony (below).

## Integration plan for the 2026-12-12 library list (night run)

Tasks 01-15 are `scripts/night_run/tasks/*.md`, run by `scripts/night_run/run.sh`
(one fresh kiro-cli session per task, sequential, timed; results in
`scripts/night_run/results/`). Estimates recalibrated on measured pace: the
2026-12-12 integration of 10 module groups took 1.5 h, about 10-20 min per group.

| task | group | content | est. |
|---|---|---|---|
| 01 | cleanup | README section, lazy imports in explainable_ai | 20 min |
| 02 | access | ai_algorithms CLI + browser-chat agent tools | 45 min |
| 03 | G3 MCP | FastMCP server exposing ai_algorithms | 30 min |
| 04 | G1 LLM gateway | LiteLLM adapter, Instructor structured output, PydanticAI | 40 min |
| 05 | G8 documents, PII | MarkItDown, Presidio with Polish recognizers | 30 min |
| 06 | G2 agent frameworks | verify LangChain/LangGraph/CrewAI/AutoGPT live; Agents SDK, ADK | 60 min |
| 07 | G6 vector DBs | Weaviate, Milvus, pgvector, Qdrant in Docker, live verify | 40 min |
| 08 | G5 RAG frameworks | Haystack, txtai, DSPy, LightRAG; benchmark | 60 min |
| 09 | G7 evaluation | DeepEval, RAGAS live; Langfuse, Evidently, MLflow | 40 min |
| 10 | G9 dataframes | Polars, DuckDB, Ibis adapters; Dask, PySpark verify | 30 min |
| 11 | G15 ontologies | owlready2 reasoning, SHACL, Wikidata/Wikipedia/Wiktionary | 50 min |
| 12 | G16 Polish resources | TextBlob, corpus loaders, sjp.pl word list | 40 min |
| 13 | G11 AutoML | FLAML, AutoGluon, H2O, PyCaret, auto-sklearn, MLJAR | 60 min |
| 14 | G14 GUI, charts | Streamlit app, chart adapters verify, plotnine, pyecharts, folium, great_tables | 45 min |
| 15 | TODO concepts | perceptron, RNN, greedy/DP, CLIP, SimCLR | 60 min |

Not scheduled: G4 n8n (Docker, after task 02/03), G10 data engineering (Prefect,
data quality, scraping), G12 Lightning/fastai, G13 REST/BentoML/Ray, G18 desktop tools
(FFmpeg/VLC need `sudo apt install`), G19 dev tooling (ty, Pyrefly, ruff, black).
Skipped: G17 GPU-only (RAPIDS, Unsloth, vLLM), commercial or licensed (Tableau,
Power BI, Statistica, Mathcad, MATLAB, Fiddler, Snowflake, Pentaho, Stardog,
Palantir), unmaintained (Polyglot, AllenNLP). Unclear, need clarification:
GPT-6, Delve, Hyper3D MCP, Web 3.0. The LaTeX chart library: in
`~/repo/github/neuroanimal.github.io/finance/inflation/code/` - matplotlib pgf/TikZ
backend, great_tables, datapane; which one was meant is to be confirmed.

## Diachrony (z22) - postponed

Diachronic analysis of a language system: how forms, meanings and usage change
over time. There is no ready-made package worth wrapping; it is our own work on
historical corpora. Today only the marker exists: `AnalysisLayer.DIACHRONY` and
`ProviderCapabilities.supports_diachronic` in `code/common/nlp/`, and the Stanza
provider reports `False`. Steps when it is taken up:

- choose corpora with dates (e.g. Polish: NKJP slices by year, Polona OCR texts,
  the diachronic corpus of Polish (KorBa, 17th-18th c.), Wikipedia revisions);
- normalise historical spelling before analysis (Morfeusz 2 and spaCy expect
  modern Polish);
- semantic change: train word2vec per time slice (`TextMining.train_word2vec`),
  align the spaces (orthogonal Procrustes) and rank words by cosine distance
  between slices;
- frequency change: n-gram counts per slice (`TextMining.ngram_counts`), with
  significance testing;
- expose the result as a provider with `supports_diachronic=True` under the NLP
  provider contract.

First slice done 2026-12-14 (night run task 31): `ai_algorithms/text/diachrony.py`
(`split_by_period`, `Diachrony.semantic_change` with orthogonal Procrustes,
`frequency_change` with a G2 test), unit test on a synthetic corpus, and a demo on 13
Wolne Lektury books (`scripts/demos/diachrony_wolnelektury.py`, report in
`scripts/demos/results/`). `supports_diachronic` stays `False`: no NLP provider wraps
it yet. Still open, in this order:

- spelling normalisation of the old slice (e.g. `potym`, `mię`, `tedy`, `okazyjej`
  show up as frequency changes that are partly spelling);
- stability: average distances over several seeds (top 10 overlaps only partly
  between seeds 0, 1 and 2) or use a bootstrap, and report the spread;
- more than two slices on a real corpus (17th, 18th, 19th c.) and a per-genre
  control, since the two slices differ in genre (chronicle and sermon against novel);
- lemmatised counts (Morfeusz 2), so `państwo` and `państwa` count together;
- a provider with `supports_diachronic=True` once the above is stable.

## Follow-ups from the 2026-12-12 integration

- spaCy provider under the NLP contract: DONE (`spacy_provider.py`, `spacy_factory.py`, 2026-12-14).
  Open: named entities live in `analysis.metadata["named_entities"]` because the canonical model has
  no entity class or layer; add one to the shared model (add-only) and move them; `analyze_in_context`
  (execution contract, timeouts) and shared pipelines via ResourceManager like Stanza; make
  `LinguisticAnalyzer` use the provider; English relations are ClearNLP, not UD (a UD converter would
  be needed for a common scheme).
- (done 2026-12-14, task 28) Polish TrOCR: `OCR(htr_model="polish")` = `PET3R12/trocr-base-polish-handwriting`
  (the only Polish handwriting TrOCR on the Hub, no model card). Open: test on real Polish
  handwriting scans (no handwriting font is installed here; printed lines read poorly with both models);
  the LoRA adapter `slawa188/trocr-polish-latin-cursive-galicia-lora` (49 MB, historical cursive, needs
  its 2.4 GB base `meldynamics/polish-metrical-htr-experimental`) was not tried.
- (done 2026-12-14, task 28) Polish NLI: mDeBERTa-v3-base 20/20 vs default 16/20. Open:
  `joeddav/xlm-roberta-large-xnli` (2.2 GB) was not downloaded (metered network, 5 GB task budget); make
  mDeBERTa the default NLI model if 26 s per 20 sentences on CPU is acceptable.
- `explainable_ai` imports shap / lime / pgmpy at module level, so every import of
  `ai_algorithms` loads torch and prints a pgmpy FutureWarning; make them lazy like
  TensorFlow (`_optional.installed` / `require`).
- CFG Back-End venv (`~/repo/gerrit/ciqh.pc/backend/.venv`): sentencepiece 0.2.3 needs
  protobuf >= 7 but the venv pins protobuf 6.33.6, so every SentencePiece tokenizer
  (TrOCR, XLM-R, MarianMT conversion) fails there. Not ours to change; the isolated
  `~/repo/.venv.ai313` uses its own sentencepiece 0.2.1.

## Follow-ups from the 2026-12-13 night run (06_agent_frameworks)

- CrewAI, AutoGen, Haystack, Semantic Kernel, Griptape, Langroid, Outlines, AutoGPT adapters are
  still verified only with stand-in objects; `crewai` and `langchain-openai` conflict with the
  Back-End constraints of `.venv.ai313` (a separate venv without `be_constraints.txt` would do).
- `test_framework_adapters_live.py` covers LangChain, LangGraph, OpenAI Agents SDK and Google ADK
  without tools; add a tool-calling agent test with a model that supports tools (`llama3.1:8b`).
