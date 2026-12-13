"""
Compare RAG stacks (adapters) on a retrieval set.

``retrieval_evaluator`` compares embedders inside one pipeline; this module
compares whole stacks - Haystack, txtai, LlamaIndex, LangChain, DSPy,
LightRAG, native - on the same documents and queries, each with the embedder
named in its spec. The report has the same shape as the embedder report
(``embedder`` holds the spec), so the CLI renders it with the same tables.

Spec: ``<stack>[:<embedder spec>]``, for example ``langchain:ollama:bge-m3``,
``haystack`` (BM25, no embedder),
``txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`` (txtai loads its own
model by name) or ``lightrag:ollama:bge-m3`` (needs an LLM, ``llm_factory``). A stack that cannot run is recorded as FAIL with the error.
"""

import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Sequence

from ai_platform.backend.domain_layer.business_logic.rag_benchmark.retrieval_sets import (
    RetrievalSet,
)
from ai_platform.backend.service_layer.macro.rag_benchmark.retrieval_evaluator import (
    REPORT_SCHEMA,
)
from ai_platform.common.evaluation.retrieval_metrics import aggregate_retrieval, score_query

STACKS = {
    "native": ("ai_platform.common.rag.native_rag_adapter", "NativeRAGAdapter"),
    "haystack": ("ai_platform.common.rag.haystack_rag_adapter", "HaystackRAGAdapter"),
    "txtai": ("ai_platform.common.rag.txtai_rag_adapter", "TxtaiRAGAdapter"),
    "llamaindex": ("ai_platform.common.rag.llamaindex_adapter", "LlamaIndexAdapter"),
    "langchain": ("ai_platform.common.rag.langchain_rag_adapter", "LangChainRAGAdapter"),
    "dspy": ("ai_platform.common.rag.dspy_rag_adapter", "DSPyRAGAdapter"),
    "lightrag": ("ai_platform.common.rag.lightrag_adapter", "LightRAGAdapter"),
}


def make_adapter(spec: str, llm_factory: Optional[Callable[[], Any]] = None):
    """Build and initialise the stack named in ``spec`` (see module docstring)."""
    import importlib  # pylint: disable=import-outside-toplevel
    stack, _, embedder = spec.partition(":")
    if stack not in STACKS:
        raise ValueError(f"unknown RAG stack {stack!r}; known: {sorted(STACKS)}")
    module, cls = STACKS[stack]
    adapter = getattr(importlib.import_module(module), cls)()
    config: Dict[str, Any] = {"chunk_size": 4000, "chunk_overlap": 0}
    if stack == "txtai":
        if embedder:
            config["path"] = embedder.split(":", 1)[-1]
    elif embedder:
        config["embedder"] = embedder
    if stack == "lightrag":
        if llm_factory is None:
            raise ValueError("lightrag needs an LLM (llm_factory)")
        config["llm"] = llm_factory()
    adapter.initialize(config)
    return adapter


def _evaluate_one(spec: str, retrieval_set: RetrievalSet, top_k: int,
                  llm_factory) -> Dict[str, Any]:
    documents = retrieval_set.by_id
    start = time.perf_counter()
    adapter = make_adapter(spec, llm_factory)
    try:
        adapter.ingest([{"id": d.doc_id, "text": d.text, "metadata": {"language": d.language}}
                        for d in retrieval_set.documents])
        index_seconds = time.perf_counter() - start
        rows, by_direction = [], defaultdict(list)
        start = time.perf_counter()
        for query in retrieval_set.queries:
            ranked = [s["document_id"] for s in adapter.retrieve(query.text, top_k)]
            scores = score_query(ranked, query.relevant)
            direction = query.direction(documents)
            by_direction[direction].append(scores)
            rows.append({"embedder": spec, "query_id": query.query_id, "query": query.text,
                         "direction": direction, "relevant": list(query.relevant),
                         "ranked": ranked, **scores})
        query_seconds = time.perf_counter() - start
    finally:
        adapter.shutdown()
    return {
        "embedder": spec, "status": "PASS", "index_seconds": round(index_seconds, 3),
        "query_seconds_mean": round(query_seconds / len(retrieval_set.queries), 4),
        "metrics": aggregate_retrieval([{k: r[k] for k in r if k.startswith(("hit", "recall"))
                                         or k == "rr"} for r in rows]),
        "by_direction": {d: aggregate_retrieval(v) for d, v in sorted(by_direction.items())},
        "queries": rows,
    }


def evaluate_adapters(retrieval_set: RetrievalSet, specs: Sequence[str], top_k: int = 5,
                      llm_factory: Optional[Callable[[], Any]] = None,
                      progress: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
    """Evaluate each stack spec; one that cannot run is recorded as FAIL."""
    results: List[Dict[str, Any]] = []
    for spec in specs:
        if progress:
            progress(f"stack {spec}")
        try:
            results.append(_evaluate_one(spec, retrieval_set, top_k, llm_factory))
        except Exception as exc:  # pylint: disable=broad-exception-caught
            # Any stack failure (missing package, server down) is a result, not a crash.
            results.append({"embedder": spec, "status": "FAIL",
                            "error_type": type(exc).__name__, "error": str(exc)[:300]})
    return {"schema": REPORT_SCHEMA, "retrieval_set": retrieval_set.name,
            "retrieval_set_version": retrieval_set.version,
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "top_k": top_k, "documents": len(retrieval_set.documents),
            "queries": len(retrieval_set.queries), "results": results}
