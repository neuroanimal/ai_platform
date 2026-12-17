# TODO

Only open items. What the night runs finished is in
[scripts/night_run/results/summary.md](scripts/night_run/results/summary.md)
(tasks 01-31, 2026-12-12..14) and one result file per task; what works and what
does not is in [doc/VERIFIED.md](doc/VERIFIED.md). Closed on 2026-12-14 (task 32):
the integration plan for the 2026-12-12 library list (tasks 01-15), items 0 and 0a-0f,
concepts z4, z6, z7, z, o, r, v (first versions), the spaCy provider, Polish TrOCR and
NLI, the explainable_ai defects, the second venv `.venv.ai-free`, the Langfuse server run,
the LaTeX chart library (matplotlib PGF and great_tables; datapane does not install), the
H2O test failure and the Gemini 404 (retired model id, not the key).

## Next, in this order (agreed 2026-12-12)

- Import time: make scikit-learn/scipy/pandas lazy in ai_algorithms (PEP 562 `__getattr__` in `__init__.py`); about 1 s of 1.35 s remains (night run 67).

- **Venv refresh** (night run 59, 2026-12-17): `make test-all-venvs` green in all four venvs, no regressions;
  [x] done. ai311 runs without xdist (17 s); ai313 takes about 3.5 min. Run again in night run 68 after tasks 60 to 67:
  5 tests failed (`shutil.which` fakes without the `path` argument, since the TinyTeX lookup); fixed, all green.

- **Polyglot pl/en** (night run 55, 2026-12-17): sentiment works (`polyglot_nlp.py`, source and pickle check in its
  docstring). NER, morphology, transliteration, POS for pl and en: no model source exists (checked 2026-12-17:
  Stony Brook 403, GCS bucket 403 billing, Wayback empty, polyglot3 HF mirror has 25 other languages); use spaCy /
  Morfeusz 2 / Stanza instead. Optional, NOT downloaded: embeddings mirror `Word2vec/polyglot_words_embeddings_pol` (65 MB).

- [x] **GitHub Pages demo** (Greg, 2026-12-14): done in night runs 54, 56, 57, 63, 64 (static page, interactive Pyodide
  page with 11 demos, local-mode page). Commits are in `neuroanimal.github.io`, NOT pushed (Greg pushes after review).

0. **Zero-shot follow-ups** (night runs 47, 50): done: `onnx-fp32` recommended, quantization variants tried
   (none beats int8 19/20). Open: harder test set; quantize only selected layers (keep attention and the
   classifier head in fp32) if a small model is needed; `optimum-onnx` when the Back-End pins allow.
   The test set is easy (embedding also 20/20): build a harder one before ranking the methods.

1. **Free venv follow-ups** (night runs 21, 23, 39): done for `pycaret` and `datapane` in
   `.venv.ai311` (night run 39). Open: `.venv.ai311` has no seaborn: its Seaborn tests skip. [x] `auto-sklearn` done in night run 44 (`.venv.ai39`, Python 3.9.25); Polyglot NER/transliteration models and AllenNLP pretrained predictors stay unverified (model server returns 403). Datapane pages load JS from `datapane-cdn.com`: check once that it is still served.
1b. Open after night run 45: `ty`/`pyrefly` were not re-run on the new `smac_search`, `_fit_tabpfn`, `bento/`; TabPFN v2.5+ is gated (browser licence) and not used; Bento service is not containerised (`bentoml build`/`containerize` not tried).
2. [x] **Static-check findings in ai_algorithms**: done in night run 33 (ruff 0, ty 0, pyrefly 0; see
   `scripts/night_run/results/33_static_checks.md`).
3. **Diachrony** (z22), in this order:
   - done in night run 37: spelling rules (`diachrony_prep.py`), lemmas, 5-seed stability
     (`diachrony_stability.py`); top-30 overlap 0.50 to 0.61, so only the top 3 to 5 are reproducible;
     open: bootstrap over documents, lemma vote picks `tenże` for `ten`, `tedy`-type archaisms;
   - DONE 2026-12-14 (task 41): three slices (17th, 18th, 19th c., Wolne Lektury, epoch as date proxy),
     bootstrap over paragraphs and over books (`diachrony_bootstrap.py`), genre baseline in the 19th c.;
     result `doc/report/diachrony_slices.html`: top-30 overlap 0.05 to 0.11, equal to the genre baseline,
     so no change is stable beyond genre; open: bigger slices (the 17th c. has only 5 prose books),
     real dates instead of epochs, more than 20 replicates, a lemma or frequency based control;
   - a provider with `supports_diachronic=True` once stable (it stays `False` today);
   - DONE 2026-12-14 (task 40): `Corpus` plugged into `TextMining`, `Diachrony.fit(corpus, edges=...)` and `lemmatise_texts`; lemma vote prefers the form itself.

### Decisions needed (Greg)

- **Decided 2026-12-14 (Greg):** paid LLM APIs (OpenAI, Anthropic, DeepSeek, Mistral, xAI, Qwen, Together,
  Azure) stay verified with fakes only; no top-up. Keys are only checked through the free metadata endpoints
  (`api_keys_cli`). LangSmith EU needs `LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com`.
- **Done (night runs 45, 46, 47):** Prefect 3.9.8 in `.venv.ai-free` (the adapter handles 1.x and 3.x; `soda-core`
  stays `ResolutionImpossible`); BentoML 1.4.40 in `.venv.ai-free`; Ray 2.61.0 in `.venv.ai313` (`RayAdapter`);
  mDeBERTa is the default NLI model (ONNX fp32 recommended over int8).

### Diachrony - continue later

Kept for later (Greg, 2026-12-14); nothing of this is being done now.
- Corpora used so far: Wolne Lektury, three epochs (17th, 18th, 19th century) used as a proxy for dates,
  about 2.3 MB of text per slice, about 15 MB of texts in all; the 17th century has only 5 prose books.
- Next options: (1) Polona OCR texts with real dates; (2) NKJP-based or Hugging Face Polish corpora that carry
  dates; (3) Wikisource sorted by century; (4) contextual embeddings instead of word2vec.

## Open points by area

### Interfaces and access
- MCP server: spawned over stdio and called (list tools, keywords, available_methods) with the official `mcp` 2.3 client (task 42). Registration in a real kiro-cli session was still never done (non-interactive mode disables MCP).
- Chat tools: `qwen3:4b-instruct` drove the agent to `extract_keywords` (task 42); only keywords tried, not translate/classify/analyze/ocr.
- REST API: the optional `AIP_REST_API_KEY` / `X-API-Key` check exists (task 34) but is a shared
  secret (task 70 added multi-key, 401/403, rate limit, body limit, CORS off; tested with
  TestClient). Still: no TLS, no per-user keys, not tried by a real client over HTTP.
- Wired in task 34 (CLI, MCP, REST; Streamlit: PII and documents) and tested with fakes or tiny
  real inputs only: `algorithms/`, perceptron, RNN, CLIP, SimCLR, PII, documents. Never run
  through a real kiro-cli session, a real CLIP model or a real PDF; the Streamlit documents
  upload and the REST `/clip` upload with a real image are untested end to end.
- `LiteLLMAdapter` is in the chat_service providers and the llm_benchmark provider maps (task 34),
  but only against a stand-in `completion`: not run through the chat UI or a benchmark against
  a real Ollama / hosted model via LiteLLM (set `AIP_LITELLM_MODELS`).
- Streamlit: OCR page run with AppTest on a generated PNG with real Tesseract (task 42); the documents page with AppTest (HTML upload, task 71); all eight pages clicked through in real Chromium with `scripts/streamlit_browser_tour.py` (task 71, screenshots in `scripts/night_run/results/71_screenshots/`). Not driven: the engine options easyocr/paddleocr/TrOCR, other upload formats (pdf, docx), headed or other browsers.

### LLM, agents, RAG
- `instructor` was installed with `--no-deps` (needs `jiter<0.19`, the Back-End pins 0.19.0);
  `pip check` complains. Recorded in `PYTHON_VERSIONS.md` (task 34).
- Agent adapters: AutoGen, Haystack (framework), Semantic Kernel, Griptape, Langroid and Outlines
  were verified live against Ollama in task 36 (done). Still not verifiable: AutoGPT (deliberate
  `NotImplementedError`), Canopy, Verba (no installable version), Embedchain (needs its own venv,
  about 42 MB; decision needed). GradientJ, LangDock, Akka: not mentioned in any run.
- Tool-calling: harder cases done (task 35, `doc/report/benchmarks/2026-12-14/tool_calling_hard.*`,
  `scripts/benchmarks/tool_calling_hard.py`). Open: a `tool_error` variant where the framework's
  own error handler is switched on (LangChain `handle_tool_error`, PydanticAI `ModelRetry`), more
  than one run per cell, and a tool-calling model larger than 4B that is not Llama.
- RAG: Canopy, Embedchain, Verba could not be run (task 36); RAGFlow never run.
- Anthropic default live model `claude-3-5-haiku-latest` and the xAI, Together and DashScope
  defaults in `api_keys_cli --live` are unverified guesses (override with `AIP_LIVE_MODEL_*`).
- `.env.example`: every placeholder is now commented out (`# NAME=`), fixed in task 34.

### Vector databases, evaluation, low-code, data
- Lantern and Pinecone not run live; Elasticsearch, OpenSearch, LanceDB, SQLite and txtai have
  no `where`/`delete` and were not run live. Milvus was not re-run after the Qdrant pin.
- Langfuse: tested against a self-hosted v3 server only (v4 untested); the Cloud read test is
  skipped: port it to `/api/public/v2/observations` and `/v3/scores`; `.env` `LANGFUSE_HOST`
  holds an unexpanded `${LANGFUSE_BASE_URL}`. The SDK 5.x silently drops scores on a v3 server
  (worked around in the adapter): report upstream.
- [x] `ragas_adapter.py` docstring corrected (task 60).
- [x] n8n adapter `delete_workflow` added (task 60; tested with the fake server, not live; `deactivate` stays internal to it).
- Data frames: [x] `duckdb<2` pinned in the `ibis` extra (task 72); [x] Dask `_require_df` now returns the frame, [x] pyspark `head`/`describe` return pandas (task 60); still open: pyspark `save` writes a directory; add the new
  engines to `code/common/engine/df/README.md`; R and Julia adapters untested.
- [x] Optional great-expectations backend (`check(frame, backend="great_expectations")`, only when installed) and a live `fetch_text` test (task 72).
- [x] `catboost_info/` git-ignored and untracked (task 60).
- An orphan H2O JVM (pid 154323, from the killed task 13) was still running on 2026-12-14
  (task 38 checked, did not kill it): kill it by PID yourself.

### Charts, LaTeX
- Plotly PNG/SVG needs kaleido (needs Chrome); ggplot2 needs R; Asymptote and MetaPost are not
  installed.
- [x] `find_tool` (util/cli_runner) also looks in `~/.TinyTeX/bin/*` (task 60).

### Text, NLP, knowledge, models
- spaCy provider: named entities live in `analysis.metadata["named_entities"]` because the
  canonical model has no entity class or layer: add one (add-only) and move them;
  `analyze_in_context` (execution contract, timeouts) and shared pipelines via ResourceManager;
  make `LinguisticAnalyzer` use the provider; English relations are ClearNLP, not UD.
- Polish TrOCR: test on real Polish handwriting scans; the LoRA adapter
  `slawa188/trocr-polish-latin-cursive-galicia-lora` (needs a 2.4 GB base) was not tried.
- Hub downloads in `.venv.ai313` fail on gzip-encoded small files and stall on xet-backed big
  files (`httpx2`): fix or replace the download path (curl worked).
- CLIP verified only on synthetic colour images; SimCLR: bigger images, other augmentations.
- PII: [x] `detect(merge_overlaps=True)` merges overlaps (opt-in, task 60); Polish phone has no checksum, so `valid_phone_pl`
  now applies the number plan (mobile prefixes, landline area codes, 800/801/70x; task 73); REGON 9 and 14
  checked against constructed vectors (task 73); REGON 9
  digits collides about 1 in 11; construction takes about 20 s.
- Corpora: [x] SJP odmiany parser and lookup (`load_sjp_odmiany`; format assumed, real odm.txt not checked, task 72); `clarin-pl/polemo2-official`
  not run live.
- Ontology: [x] persistent Oxigraph `path=` (write, reopen, query), remote-IRI `Ontology.load` (FOAF, 44 KB), HermiT
  `infer_property_values` (new `reason(..., infer_property_values=)`) tested (task 74). Pellet NOT run: owlready2 0.51's
  `jena-arq-fixed2.10.0.jar` has class files of version 69 (Java 25), installed Java is 21; tests skip. Needs a JDK 25.
- CFG Back-End venv (not ours to change): sentencepiece 0.2.3 needs protobuf >= 7 but the venv
  pins 6.33.6, so SentencePiece tokenizers fail there; `.venv.ai313` uses its own 0.2.1.
- (z8) proprioception: only Gymnasium/MuJoCo body-state environments are close; probably out
  of scope.

## Not scheduled
Skipped: GPU-only (RAPIDS, Unsloth, vLLM), commercial or licensed (Tableau, Power BI,
Statistica, Mathcad, MATLAB, Fiddler, Snowflake, Pentaho, Stardog, Palantir), unmaintained
(Polyglot, AllenNLP), platforms (Airflow, Dagster, dbt, Airbyte). Desktop tools (FFmpeg, VLC)
need `sudo apt install`. Unclear, need clarification: GPT-6, Delve, Hyper3D MCP, Web 3.0.
