"""Unit tests of the RAG stack comparison (no servers, no extra packages)."""

import pytest

from ai_platform.backend.service_layer.macro.rag_benchmark.adapter_evaluator import (
    evaluate_adapters,
    make_adapter,
)
from ai_platform.backend.service_layer.macro.rag_benchmark.retrieval_evaluator import (
    get_retrieval_set,
)


def test_native_hashing_stack_is_reported_like_an_embedder():
    """The report has the embedder report's shape, with the spec in ``embedder``."""
    report = evaluate_adapters(get_retrieval_set("bilingual_retrieval"), ["native:hashing"], top_k=3)
    result = report["results"][0]
    assert result["status"] == "PASS" and result["embedder"] == "native:hashing"
    assert len(result["queries"]) == report["queries"]
    assert 0 <= result["metrics"]["hit@1"] <= 1


def test_unknown_stack_is_a_failed_result_not_a_crash():
    """A stack that cannot be built is recorded as FAIL with the reason."""
    report = evaluate_adapters(get_retrieval_set("bilingual_retrieval"), ["nosuchstack"])
    assert report["results"][0]["status"] == "FAIL"
    assert "nosuchstack" in report["results"][0]["error"]


def test_lightrag_without_llm_is_refused():
    """LightRAG extracts its graph with an LLM, so make_adapter demands one."""
    with pytest.raises(ValueError):
        make_adapter("lightrag:hashing")
