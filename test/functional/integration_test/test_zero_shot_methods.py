"""Zero-shot methods: validation and a fake LLM run without models; NLI ONNX and a real LLM
skip when the model or the server is missing."""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel,too-few-public-methods
import json
import urllib.request

import pytest

from ai_platform.backend.service_layer.ai_algorithms.text.zero_shot import (
    DEFAULT_NLI_MODEL, ZeroShotClassifier)
from ai_platform.common.llm.chat_result import ChatResult

LABELS = ["sport", "polityka", "ekonomia"]


class FakeLLM:
    """Adapter that answers 'B' with log-probabilities, or without them."""

    def __init__(self, with_logprobs):
        self.with_logprobs = with_logprobs

    def chat_completion(self, messages, **kwargs):
        assert kwargs["max_tokens"] <= 4 and "B) polityka" in messages[0]["content"] \
            or "yes" in messages[0]["content"]
        raw = None
        if self.with_logprobs:
            top = [{"token": "B", "logprob": -0.1}, {"token": "A", "logprob": -2.5},
                   {"token": "Answer", "logprob": -3.0}]
            raw = {"choices": [{"logprobs": {"content": [{"top_logprobs": top}]}}]}
        return ChatResult(text="B", model="fake", raw=raw)


def test_defaults_and_validation():
    assert ZeroShotClassifier("nli").model_name == DEFAULT_NLI_MODEL
    assert "mDeBERTa" in DEFAULT_NLI_MODEL
    with pytest.raises(ValueError):
        ZeroShotClassifier("embedding", backend="onnx")
    with pytest.raises(ValueError):
        ZeroShotClassifier("nli", backend="tensorrt")
    assert ZeroShotClassifier("nli", backend="onnx").onnx_path().name == "model_int8.onnx"
    assert ZeroShotClassifier("nli", backend="onnx-fp32").onnx_path().name == "model_fp32.onnx"


def test_llm_scores_from_logprobs():
    clf = ZeroShotClassifier("llm", llm=FakeLLM(True))
    result = clf.classify(["Sejm uchwalił ustawę."], LABELS)[0]
    assert result.label == "polityka"
    assert result.scores[0] > 0.8 and abs(sum(result.scores) - 1.0) < 1e-6
    assert set(result.labels) == set(LABELS)


def test_llm_without_logprobs_gives_one_and_zero():
    result = ZeroShotClassifier("llm", llm=FakeLLM(False)).classify(["x"], LABELS)[0]
    assert result.label == "polityka"
    assert result.scores == [1.0, 0.0, 0.0]


def test_nli_onnx_int8_matches_torch_mostly():
    pytest.importorskip("onnxruntime")
    hub = pytest.importorskip("huggingface_hub")
    if not isinstance(hub.try_to_load_from_cache(DEFAULT_NLI_MODEL, "config.json"), str):
        pytest.skip("mDeBERTa not in the Hugging Face cache")
    texts = ["Reprezentacja Polski wygrała mecz eliminacyjny 2:0.",
             "Narodowy Bank Polski pozostawił stopy procentowe bez zmian.",
             "Sejm uchwalił nowelizację ustawy o wyborach."]
    expected = ["sport", "ekonomia", "polityka"]
    for backend in ("onnx-fp32", "onnx"):
        out = ZeroShotClassifier("nli", backend=backend).classify(texts, LABELS)
        assert [r.label for r in out] == expected, backend


def test_llm_ollama_live():
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2) as response:
            tags = json.load(response)
    except OSError:
        pytest.skip("Ollama is not running")
    if not any(m["name"].startswith("qwen3:4b-instruct") for m in tags["models"]):
        pytest.skip("qwen3:4b-instruct is not installed")
    out = ZeroShotClassifier("llm").classify(
        ["Inflacja w październiku spadła do poziomu 4,5 procent."], LABELS)[0]
    assert out.label == "ekonomia"
