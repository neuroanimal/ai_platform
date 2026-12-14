"""LiteLLM as a chat / benchmark provider: base_url alias, model list, streaming. Fakes only."""
# pylint: disable=invalid-name,missing-function-docstring,import-error,no-name-in-module,line-too-long,unreachable
import pytest

from ai_platform.backend.service_layer.macro.chat import chat_service
from ai_platform.backend.service_layer.macro.chat.chat_service import ChatService
from ai_platform.backend.ui_layer.cli import llm_benchmark_cli
from ai_platform.common.llm.litellm_adapter import LiteLLMAdapter
from ai_platform.common.llm.llm_exception import LLMConfigurationError, LLMNotInitializedError


def fake_stream(seen=None):
    """A ``litellm.completion`` stand-in that streams "4", "2" and a final usage chunk."""
    seen = {} if seen is None else seen

    def completion(**kwargs):
        seen.update(kwargs)
        yield {"choices": [{"delta": {"content": "4"}, "finish_reason": None}]}
        yield {"choices": [{"delta": {"content": "2"}, "finish_reason": "stop"}]}
        yield {"choices": [], "usage": {"total_tokens": 7}}
    return completion


def test_base_url_is_an_alias_of_api_base_and_empty_is_ignored():
    adapter = LiteLLMAdapter()
    adapter.initialize({"model": "m", "base_url": "http://x:1", "completion_fn": fake_stream()})
    assert adapter.default_params["api_base"] == "http://x:1"
    adapter.initialize({"model": "m", "base_url": "", "completion_fn": fake_stream()})
    assert "api_base" not in adapter.default_params


def test_list_models_from_config_and_from_environment(monkeypatch):
    adapter = LiteLLMAdapter()
    adapter.initialize({"model": "m", "models": ["a/x", " b/y ", ""], "completion_fn": fake_stream()})
    assert adapter.list_models() == ["a/x", "b/y"]
    monkeypatch.setenv("AIP_LITELLM_MODELS", "ollama/qwen2.5:0.5b, openai/gpt-4o-mini")
    adapter.initialize({"model": "m", "completion_fn": fake_stream()})
    assert adapter.list_models() == ["ollama/qwen2.5:0.5b", "openai/gpt-4o-mini"]
    monkeypatch.delenv("AIP_LITELLM_MODELS")
    adapter.initialize({"model": "m", "completion_fn": fake_stream()})
    assert adapter.list_models() == []


def test_stream_chat_yields_chunks_with_finish_and_usage():
    seen = {}
    adapter = LiteLLMAdapter()
    adapter.initialize({"model": "ollama/q", "completion_fn": fake_stream(seen)})
    chunks = list(adapter.stream_chat([{"role": "user", "content": "6*7"}], max_tokens=5))
    assert "".join(c.text for c in chunks) == "42"
    assert chunks[1].finish_reason == "stop" and chunks[-1].usage == {"total_tokens": 7}
    assert seen["stream"] is True and seen["model"] == "ollama/q" and seen["max_tokens"] == 5


def test_stream_chat_errors():
    adapter = LiteLLMAdapter()
    with pytest.raises(LLMNotInitializedError):
        list(adapter.stream_chat([{"role": "user", "content": "x"}]))
    adapter.initialize({"model": "m", "completion_fn": fake_stream()})
    with pytest.raises(LLMConfigurationError):
        list(adapter.stream_chat([]))

    def boom(**_kw):
        raise ConnectionError("down")
        yield  # pragma: no cover  (makes this a generator like the real stream)
    adapter.initialize({"model": "m", "completion_fn": boom})
    with pytest.raises(Exception, match="down"):
        list(adapter.stream_chat([{"role": "user", "content": "x"}]))


def test_chat_service_offers_litellm_models_with_a_provider_prefix(monkeypatch):
    names = [p.name for p in chat_service.PROVIDERS]
    assert "litellm" in names
    provider = next(p for p in chat_service.PROVIDERS if p.name == "litellm")
    assert provider.adapter is LiteLLMAdapter and provider.base_url == ""
    monkeypatch.setenv("AIP_LITELLM_MODELS", "ollama/qwen2.5:0.5b")
    service = ChatService(providers=[provider], documents=None, embedder="hashing")
    assert [m["id"] for m in service.list_models(0)] == ["litellm:ollama/qwen2.5:0.5b"]


def test_benchmark_provider_maps_have_litellm():
    assert llm_benchmark_cli.PROVIDERS["litellm"] is LiteLLMAdapter
    assert llm_benchmark_cli.JUDGE_PROVIDERS["litellm"] is LiteLLMAdapter
