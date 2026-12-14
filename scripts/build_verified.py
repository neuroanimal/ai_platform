"""Build the verification matrix ``doc/VERIFIED.md`` and ``doc/VERIFIED.html``.

The rows are written by hand from the night-run result files
(``scripts/night_run/results/*.md``) and from the tests; nothing is guessed.
Where no source says what was run, the status is ``unknown``.

Statuses:
    live        a real library, model or server was used in a test or run
    fakes       only fakes, stand-ins or in-process fake servers were used
    not         known not to work, not installed or not tried
    unknown     no source in the repository says either way

Usage: ``python scripts/build_verified.py`` (from the repository root).
"""

# pylint: disable=line-too-long
import html
import os

VENV = ".venv.ai313"
FREE = ".venv.ai-free"

# (area, item, status, date, venv, evidence / note)
ROWS = [
    # ---- ML adapters -----------------------------------------------------
    ("ML adapters", "scikit-learn, XGBoost, LightGBM, CatBoost, PyTorch, TensorFlow, Keras, JAX", "live",
     "2026-12-14", VENV, "test/functional/integration_test/test_ml_adapters.py, real libraries, 50 random rows; "
     "run again for this document (83 passed, 1 skipped together with other adapter tests)"),
    ("ML adapters", "MXNet", "not", "2026-12-14", VENV, "mxnet is not installed, the test is skipped"),
    # ---- LLM adapters ----------------------------------------------------
    ("LLM adapters", "Ollama, LocalAI (local servers)", "live", "see note", VENV,
     "test_llm_local_live.py; per code/common/llm/README.md. Not re-run for this document; a LocalAI test "
     "was reported skipped in night run 04"),
    ("LLM adapters", "LiteLLM gateway (Ollama model)", "live", "2026-12-13", VENV, "night run 04, live test with qwen2.5:0.5b"),
    ("LLM adapters", "structured_output (Instructor) and PydanticAI adapter", "live", "2026-12-13", VENV,
     "night run 04, Ollama qwen2.5:3b; instructor installed with --no-deps (jiter pin), pip check complains"),
    ("LLM adapters", "Cohere", "live", "2026-12-14", VENV,
     "night run 26: one live completion through api_keys_cli (not through CohereAdapter); adapter itself fakes only"),
    ("LLM adapters", "Google Gemini", "live", "2026-12-14", VENV,
     "night run 26: raw HTTP, model gemini-3.5-flash-lite answered 200 (empty text, max_tokens 3). "
     "GoogleAdapter class not run live"),
    ("LLM adapters", "OpenAI, Anthropic, DeepSeek, Mistral", "fakes", "2026-12-14", VENV,
     "night run 26: key valid but the live call failed on billing (no credits or subscription); fake-server tests only"),
    ("LLM adapters", "xAI Grok", "fakes", "2026-12-14", VENV, "key is not a valid xAI key (night run 26); fakes only"),
    ("LLM adapters", "Qwen (DashScope), Together AI, Azure OpenAI", "fakes", "2026-12-14", VENV,
     "no account or key (skipped by Greg); fakes only"),
    ("LLM adapters", "Hugging Face router, Replicate, AWS Bedrock, Phi", "fakes", "2026-12-14", VENV,
     "fake server / fake client only (test_llm_hosted_adapters.py). HF and Replicate keys pass the metadata check, "
     "no completion was run"),
    # ---- Agent frameworks -----------------------------------------------
    ("AI frameworks", "LangChain, LangGraph, OpenAI Agents SDK, Google ADK, PydanticAI", "live", "2026-12-14", VENV,
     "night runs 06 and 29, Ollama; tool calling with llama3.1:8b, qwen3:4b-instruct, qwen2.5:3b: tool called "
     "and answer correct in every run (two simple tools)"),
    ("AI frameworks", "CrewAI, langchain-openai (ChatOpenAI)", "live", "2026-12-14", FREE,
     "night runs 21 and 29; they do not install in " + VENV + " (Back-End pins)"),
    ("AI frameworks", "Haystack (framework adapter) 3.2.0, Griptape 1.14.0, Outlines 1.3.3", "live", "2026-12-14", VENV,
     "night run 36, Ollama qwen2.5:3b through the OpenAI-compatible endpoint (Outlines through the ollama client)"),
    ("AI frameworks", "AutoGen 0.7.5, Semantic Kernel 1.48.0, Langroid 0.71.1", "live", "2026-12-14", FREE,
     "night run 36, Ollama qwen2.5:3b; they do not install in " + VENV + " (Back-End pins: protobuf, mcp, faker)"),
    ("AI frameworks", "AutoGPT", "unknown", "-", "-",
     "adapter is a deliberate NotImplementedError; PyPI autogpt is an unrelated 0.0.1 placeholder"),
    ("AI frameworks", "GradientJ, LangDock, Akka", "unknown", "-", "-", "no night-run result mentions them"),
    # ---- RAG -------------------------------------------------------------
    ("RAG", "native, Haystack, LlamaIndex, LangChain, DSPy, LightRAG", "live", "2026-12-13", VENV,
     "night run 08, Ollama bge-m3, 12 documents and 16 queries; reports in doc/report/benchmarks/2026-12-13/"),
    ("RAG", "txtai", "live", "2026-12-13", VENV, "night run 08, with its own MiniLM model (cannot call Ollama)"),
    ("RAG", "Embedchain", "unknown", "-", "-",
     "night run 36: 0.1.128 resolves only in " + FREE + " and would downgrade langchain, openai, pydantic there; not installed"),
    ("RAG", "Canopy, Verba", "unknown", "-", "-",
     "night run 36: canopy-sdk does not resolve or build, goldenverba has no release for Python 3.13; adapters are NotImplementedError"),
    ("RAG", "RAGFlow", "unknown", "-", "-", "no night-run result mentions it"),
    # ---- Vector DB -------------------------------------------------------
    ("Vector databases", "Chroma (memory and server), FAISS, Qdrant, Weaviate, Milvus, PGVector", "live",
     "2026-12-13", VENV, "night runs 07 and 16: Docker servers, test_vectordb_live.py, 7 passed; "
     "Qdrant server v1.16.2; Milvus 3.x needs DEPLOY_MODE=STANDALONE"),
    ("Vector databases", "Pinecone", "not", "2026-12-14", VENV,
     "never run live (no key in night run 07; the key now passes the metadata check, no adapter run)"),
    ("Vector databases", "Lantern, Elasticsearch, OpenSearch, LanceDB, SQLite, txtai (vector store)", "unknown",
     "-", VENV, "not run live; no where/delete (night run 07). Unit tests exist, their depth was not checked here"),
    # ---- Evaluation ------------------------------------------------------
    ("Evaluation", "DeepEval, RAGAS (with Ollama judge)", "live", "2026-12-14", VENV,
     "night runs 09 and 30; test_eval_live.py asserts ordering only (a 4B judge is noisy)"),
    ("Evaluation", "MLflow, Evidently", "live", "2026-12-13", VENV, "night run 09, real runs (sqlite store, K-S drift report)"),
    ("Evaluation", "Langfuse", "live", "2026-12-13", VENV,
     "night run 22: against a self-hosted v3 server in Docker; v4 server not tested; Langfuse Cloud read test is skipped "
     "(v1 read API removed)"),
    ("Evaluation", "LangSmith, HumanLoop, HF Evaluate, TensorBoard, TruLens, W&B, Mirascope", "unknown", "-", "-",
     "covered by test_evaluation_adapters.py; whether live or fakes was not checked for this document. "
     "LangSmith key passes the metadata check"),
    # ---- Low-code --------------------------------------------------------
    ("Low-code", "n8n", "live", "2026-12-13", VENV, "night run 17: Docker n8n, webhook workflow round trip"),
    ("Low-code", "Flowise, Langflow, AgentGPT, Rivet, SuperAGI", "fakes", "-", VENV, "test_lowcode_adapters.py, fake server"),
    # ---- DataFrames / pipelines -----------------------------------------
    ("Data engines", "pandas, Polars, Dask, DuckDB, Ibis, PySpark", "live", "2026-12-13", VENV,
     "night run 10, test_df_engines.py, same operations on all; ibis needs duckdb<2"),
    ("Data engines", "R and Julia data frame adapters", "not", "-", "-", "not touched or tested (night run 10)"),
    ("Data engines", "Prefect flow adapter", "live", "2026-12-13", VENV,
     "night run 18: Prefect 1.4.1 (legacy), local run; Prefect 3 impossible under the pins"),
    ("Data engines", "Prefect flow adapter, Prefect 3.9.8", "live", "2026-12-14", FREE,
     "night run 45: same adapter branches on the version, same 5 tests pass in both venvs"),
    ("AutoML", "TabPFN v2 backend (classification, regression)", "live", "2026-12-14", FREE,
     "night run 45: CPU torch, v2 weights 29 + 44 MB; refuses n > 10000"),
    ("Supervised", "smac_search (SMAC3 2.4.1)", "live", "2026-12-14", FREE, "night run 45: SVM, 10 trials"),
    ("Serving", "BentoML 1.4.40 service (SVM classifier)", "live", "2026-12-14", FREE,
     "night run 45: served on 127.0.0.1, called over HTTP, stopped"),
    ("Data engines", "Ray adapter (map, grid sweep, Ray Tune sweep)", "live", "2026-12-14", VENV,
     "night run 46: local Ray 2.61.0 in a subprocess, 4 CPUs, no dashboard"),
    ("Data engines", "Data quality checker (pandas), text web (extract_text)", "live", "2026-12-13", VENV,
     "night run 18, offline tests; fetch_text was not run against a real site"),
    # ---- Visualization ---------------------------------------------------
    ("Visualization", "Altair, Bokeh, Matplotlib, Seaborn, Vega-Lite, Chart.js, D3 (html/png/svg as declared)", "live",
     "2026-12-13", VENV, "night run 14, every declared format written for line, bar, scatter, hist"),
    ("Visualization", "Plotly", "live", "2026-12-13", VENV, "html works; png/svg need kaleido (not installed)"),
    ("Visualization", "ggplot2 (R)", "not", "2026-12-13", "-", "needs Rscript, not installed"),
    ("Visualization", "plotnine, pyecharts, folium, great_tables", "live", "2026-12-13", VENV,
     "night run 16, render to tmp_path; great_tables PNG via Playwright Chromium (night run 23)"),
    ("Visualization", "datapane (report page, .html)", "live", "2026-12-14", ".venv.ai311",
     "night run 39, file content checked; the page loads its JS from datapane-cdn.com, rendering not checked"),
    ("Visualization", "Matplotlib PGF, PGFPlots .tex", "live", "2026-12-13", VENV,
     "night run 23: TinyTeX in ~/.TinyTeX, lualatex compile in a pytest test"),
    ("Visualization", "Grafana, Metabase, Superset, Power BI, Tableau", "fakes", "-", VENV,
     "test_dashboard_adapters.py, in-process fake servers; none was available live"),
    # ---- Other tool groups ----------------------------------------------
    ("LaTeX tools", "Asymptote, MetaPost", "not", "2026-12-13", "-", "asy and mpost are not installed"),
    ("LaTeX tools", "TikZ, PGF, PGFPlots, CircuiTikZ adapters in code/common/latex", "unknown", "-", "-",
     "they find tools on PATH only; TinyTeX is not on PATH by default; no run recorded"),
    ("Prompt tools", "Jinja2, LangChain prompts, Priompt, Guidance, LMQL, PromptLayer", "unknown", "-", VENV,
     "test_prompt_adapters.py passes (run for this document); which libraries are real was not checked"),
    ("Protocols", "MCP, ACP, A2A adapters", "unknown", "-", VENV,
     "test_protocol_adapters.py passes (run for this document); no night run exercised a real peer"),
    ("Tools", "ImageMagick, GIMP, Inkscape, Dia, FFmpeg, VLC, VirtualDub, MATLAB, Octave, Mathematica, SageMath, "
     "Mathcad, SVG libraries", "unknown", "-", VENV,
     "test_tool_adapters.py passes (run for this document); desktop programs are mostly not installed, "
     "the depth of the test was not checked"),
    ("Speech", "reference-tts, template-stt, cascade", "live", "2026-12-14", VENV,
     "test_speech_adapters.py and test_speech_sts.py pass (offline baseline, no extra packages)"),
    ("Speech", "eSpeak, Piper, Festival, pyttsx3, Kokoro, Coqui, Silero, Edge, gTTS, Whisper, faster-whisper, "
     "whisper.cpp, Vosk, Wav2Vec2, NeMo, OpenAI Realtime, Gemini Live, Moshi", "not", "-", "-",
     "raise a clear error until the tool, weights or transport is configured (code/common/speech/README.md)"),
    # ---- ai_algorithms ---------------------------------------------------
    ("ai_algorithms", "OCR (Tesseract), translate (Marian pl-en), zero-shot (MiniLM), keywords (yake, keybert), "
     "analyze (spaCy pl, Morfeusz)", "live", "2026-12-13", VENV,
     "night runs 02, 16: test_mcp_tools_models.py and test_ai_algorithms_models.py, real cached models"),
    ("ai_algorithms", "Polish TrOCR (htr_model=polish)", "live", "2026-12-14", VENV,
     "night run 28: emits Polish letters, but only on printed lines (reads them poorly); no real handwriting tested"),
    ("ai_algorithms", "Polish NLI (mDeBERTa)", "live", "2026-12-14", VENV,
     "night run 28: 20/20 against 16/20 for the default on 20 sentences; since run 47 it is the default of method=nli"),
    ("ai_algorithms", "Zero-shot NLI on ONNX (int8 and fp32), zero-shot by LLM (Ollama qwen3:4b-instruct)", "live",
     "2026-12-14", VENV,
     "night run 47: int8 19/20 (0.10 s/sentence), fp32 20/20 (0.15 s) against torch 20/20 (1.6 s); LLM 20/20; one 20-sentence set; run 50: other int8 variants (per-channel, MatMul-only, static QDQ) 7 to 18/20, none better than default int8; fp32 recommended"),
    ("ai_algorithms", "Supervised, model selection, perceptron, algorithms (greedy, knapsack, LCS, Viterbi)", "live",
     "2026-12-13", VENV, "unit tests with real data (test_supervised_and_model_selection.py, test_concepts.py)"),
    ("ai_algorithms", "CNN (torch, Lightning), RNN, SimCLR, fastai tabular", "live", "2026-12-13", VENV,
     "night runs 15 and 20, digits and wine data"),
    ("ai_algorithms", "CLIP", "live", "2026-12-13", VENV, "night run 15: synthetic colour images only, no real photos"),
    ("ai_algorithms", "AutoML: FLAML, MLJAR, H2O, sklearn fallback", "live", "2026-12-14", VENV,
     "night runs 13 and 24; H2O in its own subprocess"),
    ("ai_algorithms", "AutoML: AutoGluon", "live", "2026-12-13", FREE, "night run 21"),
    ("ai_algorithms", "AutoML: PyCaret", "live", "2026-12-14", ".venv.ai311",
     "night run 39, Python 3.11, classification and regression in test_py311_venv_live.py"),
    ("ai_algorithms", "AutoML: auto-sklearn", "live", "2026-12-14", ".venv.ai39",
     "night run 44, Python 3.9, classification and regression in test_py39_venv_live.py"),
    ("ai_algorithms", "Polyglot: language detection, sentences, words", "live", "2026-12-14", ".venv.ai39",
     "night run 44; NER, transliteration and morphology unverified: model server returns 403"),
    ("ai_algorithms", "AllenNLP text classifier (toy training)", "live", "2026-12-14", ".venv.ai39",
     "night run 44, allennlp 2.10 core, no pretrained models"),
    ("ai_algorithms", "explainable_ai (SHAP, LIME, PC, SCM)", "live", "2026-12-14", VENV, "night run 25, three defects fixed with tests"),
    ("ai_algorithms", "Documents (MarkItDown), PII (Presidio, Polish recognizers), corpora, English sentiment",
     "live", "2026-12-13", VENV, "night runs 05 and 12; SJP odmiany are raw lines; clarin-pl polemo2-official not run"),
    ("ai_algorithms", "Ontology (owlready2, HermiT), SHACL, Oxigraph, LinkML, Wikimedia", "live", "2026-12-14", VENV,
     "night runs 11 and 30; Pellet, remote IRIs and persistent Oxigraph not tested"),
    ("ai_algorithms", "Diachrony (Procrustes, G2)", "live", "2026-12-14", VENV,
     "night runs 31 and 37: synthetic test, demo on 13 Wolne Lektury books, spelling rules, lemmas and 5-seed stability (top-30 overlap 0.50 to 0.61, only the top 3 to 5 reproducible); bootstrap, more slices and genre control open"),
    ("ai_algorithms", "Static checks (ruff, ty, pyrefly)", "live", "2026-12-14", VENV,
     "night run 33: ruff 17 to 0, ty 39 to 0, pyrefly 1 to 0 on ai_algorithms; Optional attributes are ignored, not yet narrowed"),
    ("ai_algorithms", "Anomaly detection, time series, computer vision, data mining, reinforcement, generative, "
     "evolutionary, unsupervised", "unknown", "-", VENV,
     "test_ai_algorithms_extensions.py exists; not checked module by module for this document"),
    # ---- NLP providers ---------------------------------------------------
    ("NLP providers", "spaCy provider (pl, en)", "live", "2026-12-14", VENV,
     "night run 27: real pl_core_news and en_core_web models through the conformance checks"),
    ("NLP providers", "Stanza provider", "unknown", "-", VENV,
     "tests use fake pipelines (night run 27); diachrony is not wired to any provider"),
    # ---- Interfaces ------------------------------------------------------
    ("Interfaces", "ai_algorithms CLI", "live", "2026-12-13", VENV, "night run 02, one integration test per command"),
    ("Interfaces", "MCP server", "live", "2026-12-13", VENV,
     "night runs 03 and 16: stdio handshake, in-memory client, all tools with real models; "
     "NOT registered in a real kiro-cli session"),
    ("Interfaces", "CLI, MCP, REST wiring of algorithms, perceptron, RNN, CLIP, SimCLR, PII, documents; REST X-API-Key; LiteLLM provider", "fakes", "2026-12-14", VENV,
     "night run 34: tests with fakes or tiny real inputs; no real kiro-cli session, CLIP model, PDF or HTTP client; LiteLLM against a stand-in completion only"),
    ("Interfaces", "REST API", "live", "2026-12-13", VENV, "night run 19: TestClient plus a live test per endpoint"),
    ("Interfaces", "Streamlit app", "live", "2026-12-13", VENV,
     "night run 14: AppTest offline; the OCR upload page was not driven with a real image"),
    ("Interfaces", "Browser chat with algorithm tools", "fakes", "2026-12-13", VENV,
     "night run 02: wiring and path confinement tested; no run with a real model-driven agent"),
]

STATUS_TEXT = {
    "live": "verified live",
    "fakes": "fakes only",
    "not": "not verified / not working",
    "unknown": "unknown",
}
STATUS_COLOUR = {"live": "#d4edda", "fakes": "#fff3cd", "not": "#f8d7da", "unknown": "#e2e3e5"}
HEADER = ("Area", "Item", "Status", "Date", "Venv", "Evidence and limits")


def build_markdown():
    """Return the Markdown version of the matrix."""
    lines = [
        "# Verification matrix",
        "",
        "Built by `scripts/build_verified.py` from the night-run result files",
        "(`scripts/night_run/results/`) and the tests. `unknown` means no source says",
        "either way. Venv `.venv.ai313` is the isolated venv, `.venv.ai-free` the one",
        "without the Back-End pins; see `PYTHON_VERSIONS.md`.",
        "",
        "- verified live: a real library, model or server was used in a test or run",
        "- fakes only: stand-in objects or in-process fake servers",
        "- not verified / not working: not installed, no key, or known to fail",
        "- unknown: not established",
        "",
    ]
    counts = {}
    for row in ROWS:
        counts[row[2]] = counts.get(row[2], 0) + 1
    lines.append("Rows: " + ", ".join(f"{text} {counts.get(key, 0)}" for key, text in STATUS_TEXT.items()) + ".")
    lines.append("")
    area = None
    for row in ROWS:
        if row[0] != area:
            area = row[0]
            lines += ["", f"## {area}", "", "| " + " | ".join(HEADER[1:]) + " |", "|---|---|---|---|---|"]
        cells = [row[1], STATUS_TEXT[row[2]], row[3], row[4], row[5]]
        lines.append("| " + " | ".join(c.replace("|", "/") for c in cells) + " |")
    return "\n".join(lines) + "\n"


def build_html():
    """Return the HTML version of the matrix (one table, coloured status)."""
    esc = html.escape
    out = [
        "<!DOCTYPE html>",
        '<html lang="en"><head><meta charset="utf-8"><title>Verification matrix</title>',
        "<style>body{font-family:sans-serif;margin:1.5em}table{border-collapse:collapse;width:100%}"
        "th,td{border:1px solid #bbb;padding:4px 8px;vertical-align:top;text-align:left}"
        "th{background:#eee}</style></head><body>",
        "<h1>Verification matrix</h1>",
        "<p>Built by <code>scripts/build_verified.py</code> from the night-run result files and the tests. "
        "<em>unknown</em> means no source says either way. Colours: green verified live, yellow fakes only, "
        "red not verified or not working, grey unknown.</p>",
        "<table><thead><tr>" + "".join(f"<th>{esc(h)}</th>" for h in HEADER) + "</tr></thead><tbody>",
    ]
    for row in ROWS:
        cells = [esc(row[0]), esc(row[1]),
                 f'<td style="background:{STATUS_COLOUR[row[2]]}">{esc(STATUS_TEXT[row[2]])}</td>',
                 esc(row[3]), esc(row[4]), esc(row[5])]
        out.append("<tr>" + "".join(c if c.startswith("<td") else f"<td>{c}</td>" for c in cells) + "</tr>")
    out.append("</tbody></table></body></html>")
    return "\n".join(out) + "\n"


def main():
    """Write both files under doc/ next to this script's repository root."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name, text in (("VERIFIED.md", build_markdown()), ("VERIFIED.html", build_html())):
        path = os.path.join(root, "doc", name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        print("written", path)


if __name__ == "__main__":
    main()
