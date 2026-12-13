"""Live test of the RAG stack adapters against a local Ollama.

Each stack ingests the bilingual retrieval set and must put the right document
first for most queries. Skipped when Ollama or the ``bge-m3`` model is missing,
or when the stack's package is not installed. Haystack is tested with BM25
(no embedder) on the English-only questions, because BM25 cannot match across
languages; the others use ``ollama:bge-m3``. LightRAG builds a knowledge graph
with an LLM (slow), so it ingests three documents with ``qwen2.5:0.5b`` and only
checks that the right document is retrieved for a question it covers.
"""

import importlib.util
import json
import urllib.request

import pytest

from ai_platform.backend.service_layer.macro.rag_benchmark.adapter_evaluator import (
    evaluate_adapters,
    make_adapter,
)
from ai_platform.backend.service_layer.macro.rag_benchmark.retrieval_evaluator import (
    get_retrieval_set,
)

OLLAMA = "http://127.0.0.1:11434"


def _ollama_models():
    """Names of the Ollama models, or an empty list when it is not running."""
    try:
        with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=3) as response:
            return [m["name"] for m in json.load(response)["models"]]
    except OSError:
        return []


MODELS = _ollama_models()
needs_bge = pytest.mark.skipif(not any(m.startswith("bge-m3") for m in MODELS),
                               reason="Ollama with bge-m3 is not available")


def _package(name):
    return pytest.mark.skipif(importlib.util.find_spec(name) is None,
                              reason=f"{name} is not installed")


@pytest.mark.parametrize("spec,package,minimum", [
    ("native:ollama:bge-m3", "ai_platform", 0.8),
    ("haystack:ollama:bge-m3", "haystack", 0.8),
    ("llamaindex:ollama:bge-m3", "llama_index", 0.8),
    ("langchain:ollama:bge-m3", "langchain_core", 0.8),
    ("dspy:ollama:bge-m3", "dspy", 0.8),
])
@needs_bge
def test_stack_retrieves_the_right_document(spec, package, minimum):
    """hit@1 of the stack on the whole retrieval set is at least ``minimum``."""
    if importlib.util.find_spec(package) is None:
        pytest.skip(f"{package} is not installed")
    report = evaluate_adapters(get_retrieval_set("bilingual_retrieval"), [spec], top_k=3)
    result = report["results"][0]
    assert result["status"] == "PASS", result.get("error")
    assert result["metrics"]["hit@1"] >= minimum


@_package("haystack")
def test_haystack_bm25_same_language():
    """BM25 finds the document for a question that shares words with it."""
    adapter = make_adapter("haystack")
    adapter.ingest([{"id": "cpi", "text": "CPI inflation measures the change in consumer prices."},
                    {"id": "fx", "text": "The USD/PLN rate is the price of one dollar in zloty."}])
    assert adapter.retrieve("What does CPI inflation measure?", 1)[0]["document_id"] == "cpi"
    adapter.shutdown()


@_package("txtai")
def test_txtai_multilingual_model_is_cross_lingual():
    """txtai with the cached multilingual MiniLM answers a Polish question over English text."""
    try:
        adapter = make_adapter("txtai:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    except Exception as exc:  # pylint: disable=broad-exception-caught
        pytest.skip(f"model not available: {exc}")
    adapter.ingest([{"id": "cpi", "text": "CPI inflation measures the change in consumer prices."},
                    {"id": "fx", "text": "The USD/PLN rate is the price of one dollar in zloty."}])
    assert adapter.retrieve("Ile złotych kosztuje dolar?", 1)[0]["document_id"] == "fx"
    adapter.shutdown()


@_package("lightrag")
@needs_bge
@pytest.mark.skipif("qwen2.5:0.5b" not in MODELS, reason="qwen2.5:0.5b is not available")
def test_lightrag_graph_rag_retrieves_chunk():
    """LightRAG ingests with an LLM-built graph and retrieves the covering chunk."""
    from ai_platform.common.llm.ollama_adapter import OllamaAdapter  # pylint: disable=import-outside-toplevel
    from ai_platform.common.rag.lightrag_adapter import LightRAGAdapter  # pylint: disable=import-outside-toplevel
    llm = OllamaAdapter()
    llm.initialize({"model": "qwen2.5:0.5b", "base_url": OLLAMA, "temperature": 0,
                    "max_tokens": 512, "timeout": 300})
    adapter = LightRAGAdapter()
    adapter.initialize({"llm": llm, "embedder": "ollama:bge-m3", "mode": "naive", "top_k": 2})
    try:
        adapter.ingest([
            {"id": "cpi", "text": "CPI inflation measures the change in consumer prices."},
            {"id": "fx", "text": "The USD/PLN rate is the price of one dollar in zloty."}])
        found = adapter.retrieve("How much is a dollar in zloty?", 2)
        assert found and found[0]["document_id"] == "fx"
    finally:
        adapter.shutdown()
