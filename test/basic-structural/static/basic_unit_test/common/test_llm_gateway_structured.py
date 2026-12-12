# pylint: disable=too-few-public-methods,attribute-defined-outside-init,import-error,no-name-in-module,wrong-import-position
"""Tests of the LiteLLM adapter, ``structured_output`` and the PydanticAI adapter.

Fakes only: a stand-in ``completion`` function for LiteLLM and an in-process
OpenAI-compatible server for Instructor and PydanticAI (real HTTP, real
libraries, no model). Live tests against Ollama are in
``test/functional/integration_test/test_llm_gateway_live.py``.
"""

import importlib.util
import json
import os
import sys

import pytest
from pydantic import BaseModel

sys.path.insert(0, os.path.dirname(__file__))

from fake_json_server import FakeJsonServer, openai_chat_answer  # noqa: E402

from ai_platform.common.framework.framework_support import FrameworkError  # noqa: E402
from ai_platform.common.framework.pydantic_ai_adapter import PydanticAIAdapter  # noqa: E402
from ai_platform.common.llm.litellm_adapter import LiteLLMAdapter  # noqa: E402
from ai_platform.common.llm.llm_exception import (  # noqa: E402
    LLMConfigurationError,
    LLMConnectionError,
    LLMNotInitializedError,
    LLMRequestError,
    LLMResponseError,
)
from ai_platform.common.llm.openai_compatible_adapter import OpenAICompatibleAdapter  # noqa: E402
from ai_platform.common.llm.structured_output import structured_output  # noqa: E402

INSTRUCTOR = pytest.mark.skipif(not importlib.util.find_spec("instructor"),
                                reason="instructor not installed")
PYDANTIC_AI = pytest.mark.skipif(not importlib.util.find_spec("pydantic_ai"),
                                 reason="pydantic-ai not installed")


class Person(BaseModel):
    """Typed answer used by the tests."""

    name: str
    age: int


def chat_route(*answers):
    """Route returning the given answers one by one (the last one repeats)."""
    state = {"n": 0}

    def route(_method, _path, _body, _headers):
        text = answers[min(state["n"], len(answers) - 1)]
        state["n"] += 1
        return 200, openai_chat_answer(text)
    return route


# ---------------------------------------------------------------- LiteLLM

def fake_completion(seen=None):
    """A ``litellm.completion`` stand-in that records its call in ``seen``."""
    seen = {} if seen is None else seen

    def completion(**kwargs):
        seen.update(kwargs)
        return {"model": kwargs["model"], "usage": {"total_tokens": 3},
                "choices": [{"finish_reason": "stop",
                             "message": {"role": "assistant", "content": "42"}}]}
    return completion


def test_litellm_requires_model():
    """A missing model name is a configuration error."""
    with pytest.raises(LLMConfigurationError):
        LiteLLMAdapter().initialize({"completion_fn": fake_completion()})


def test_litellm_chat_passes_model_and_defaults():
    """Model prefix, api_base and defaults reach ``completion``; text comes back."""
    seen = {}
    adapter = LiteLLMAdapter()
    adapter.initialize({"model": "ollama/qwen2.5:0.5b", "api_base": "http://x:1",
                        "temperature": 0, "completion_fn": fake_completion(seen)})
    result = adapter.chat_completion([{"role": "user", "content": "6*7"}], max_tokens=5)
    assert result.text == "42" and result.finish_reason == "stop"
    assert seen["model"] == "ollama/qwen2.5:0.5b" and seen["api_base"] == "http://x:1"
    assert seen["temperature"] == 0 and seen["max_tokens"] == 5
    assert adapter.generate("6*7") == "42"


def test_litellm_not_initialized_and_shutdown():
    """Use before ``initialize`` or after ``shutdown`` is refused."""
    adapter = LiteLLMAdapter()
    with pytest.raises(LLMNotInitializedError):
        adapter.generate("x")
    adapter.initialize({"model": "ollama/m", "completion_fn": fake_completion()})
    adapter.shutdown()
    with pytest.raises(LLMNotInitializedError):
        adapter.generate("x")


def test_litellm_empty_answer_and_bad_shape():
    """Empty text is an error unless allowed; a malformed response is reported."""
    adapter = LiteLLMAdapter()
    adapter.initialize({"model": "ollama/m", "completion_fn": lambda **_: {
        "choices": [{"message": {"content": ""}}]}})
    with pytest.raises(LLMResponseError):
        adapter.generate("x")
    assert adapter.chat_completion([{"role": "user", "content": "x"}],
                                   allow_empty=True).text == ""
    adapter.initialize({"model": "ollama/m", "completion_fn": lambda **_: {"nope": 1}})
    with pytest.raises(LLMResponseError):
        adapter.generate("x")


def test_litellm_translates_errors():
    """Provider exceptions become the platform's LLMError subclasses."""
    class APIConnectionError(Exception):
        """Same name as LiteLLM's class."""

    class StatusError(Exception):
        """Has a status code like LiteLLM's HTTP errors."""
        status_code = 429

    def raising(exc):
        def completion(**_):
            raise exc
        return completion

    adapter = LiteLLMAdapter()
    adapter.initialize({"model": "ollama/m", "completion_fn": raising(APIConnectionError("down"))})
    with pytest.raises(LLMConnectionError):
        adapter.generate("x")
    adapter.initialize({"model": "ollama/m", "completion_fn": raising(StatusError("slow down"))})
    with pytest.raises(LLMRequestError) as info:
        adapter.generate("x")
    assert info.value.status == 429


def test_litellm_tool_calls_parsed():
    """OpenAI ``tool_calls`` in the answer become ToolCall objects."""
    adapter = LiteLLMAdapter()
    adapter.initialize({"model": "ollama/m", "completion_fn": lambda **_: {
        "choices": [{"finish_reason": "tool_calls", "message": {
            "content": None, "tool_calls": [{"id": "c1", "function": {
                "name": "add", "arguments": json.dumps({"a": 1})}}]}}]}})
    result = adapter.chat_completion([{"role": "user", "content": "x"}])
    assert result.tool_calls[0].name == "add" and result.tool_calls[0].arguments == {"a": 1}


def test_litellm_real_library_reports_unreachable_server():
    """With the real ``litellm`` a closed port gives LLMConnectionError, not a crash."""
    if not importlib.util.find_spec("litellm"):
        pytest.skip("litellm not installed")
    adapter = LiteLLMAdapter()
    adapter.initialize({"model": "ollama/m", "api_base": "http://127.0.0.1:9", "timeout": 5})
    with pytest.raises((LLMConnectionError, LLMRequestError)):
        adapter.generate("x")


# ------------------------------------------------------- structured_output

@INSTRUCTOR
def test_structured_output_returns_typed_object():
    """A valid JSON answer is returned as the pydantic model."""
    route = chat_route('{"name": "Ada", "age": 36}')
    with FakeJsonServer({("POST", "/v1/chat/completions"): route}) as server:
        person = structured_output(server.url, "m", Person, "Who?", system="Answer in JSON.")
    assert person.model_dump() == {"name": "Ada", "age": 36}
    sent = server.requests[0]["body"]
    assert sent["messages"][0]["role"] == "system" and sent["model"] == "m"


@INSTRUCTOR
def test_structured_output_retries_on_validation_error():
    """An invalid first answer is sent back with the error and re-asked."""
    route = chat_route('{"name": "Ada", "age": "old"}', '{"name": "Ada", "age": 36}')
    with FakeJsonServer({("POST", "/v1/chat/completions"): route}) as server:
        person = structured_output(server.url, "m", Person, "Who?", max_retries=2)
    assert person.age == 36 and len(server.requests) == 2
    retry_text = json.dumps(server.requests[1]["body"]["messages"])
    assert "age" in retry_text and len(server.requests[1]["body"]["messages"]) > 1


@INSTRUCTOR
def test_structured_output_gives_up_after_retries():
    """Still invalid after ``max_retries`` raises LLMResponseError."""
    route = chat_route('{"name": "Ada"}')
    with FakeJsonServer({("POST", "/v1/chat/completions"): route}) as server:
        with pytest.raises(LLMResponseError):
            structured_output(server.url, "m", Person, "Who?", max_retries=1)
        assert len(server.requests) == 2


@INSTRUCTOR
def test_structured_output_from_adapter():
    """URL, prefix and model are taken from an initialized adapter."""
    route = chat_route('{"name": "Bo", "age": 5}')
    with FakeJsonServer({("POST", "/v1/chat/completions"): route}) as server:
        adapter = OpenAICompatibleAdapter()
        adapter.initialize({"base_url": server.url, "model": "adapter-model"})
        assert structured_output(adapter, None, Person, "Who?").name == "Bo"
        assert server.requests[0]["body"]["model"] == "adapter-model"


def test_structured_output_needs_model():
    """No model from the call and none from a URL is a configuration error."""
    with pytest.raises(LLMConfigurationError):
        structured_output("http://127.0.0.1:1", None, Person, "x", client=object())


def test_structured_output_uses_injected_client():
    """``client`` replaces Instructor (no library needed)."""
    class Completions:
        """Records the call."""
        def create(self, **kwargs):
            """Return a fixed object."""
            self.kwargs = kwargs
            return Person(name="Cy", age=1)

    class Client:
        """Minimal ``client.chat.completions`` shape."""
        chat = type("Chat", (), {"completions": Completions()})()

    client = Client()
    assert structured_output("http://x", "m", Person, "p", client=client,
                             temperature=0).age == 1
    assert client.chat.completions.kwargs["max_retries"] == 3
    assert client.chat.completions.kwargs["temperature"] == 0


# ------------------------------------------------------------ PydanticAI

def test_pydantic_ai_needs_configuration():
    """Neither agent nor server details given is an error."""
    with pytest.raises(FrameworkError):
        PydanticAIAdapter().initialize({})


def test_pydantic_ai_runs_given_agent():
    """A prebuilt agent is run and its ``output`` returned (stand-in object)."""
    class Result:
        """Run result."""
        output = Person(name="Di", age=2)

    class Agent:
        """Stand-in with ``run_sync``."""
        def run_sync(self, prompt, **_):
            """Return a fixed result."""
            self.prompt = prompt
            return Result()

    agent = Agent()
    adapter = PydanticAIAdapter()
    adapter.initialize({"agent": agent})
    out = adapter.execute({"input": "hi"})
    assert out["framework"] == "PydanticAI" and out["output"].name == "Di"
    assert agent.prompt == "hi"
    with pytest.raises(FrameworkError):
        adapter.execute({})


@PYDANTIC_AI
def test_pydantic_ai_typed_result_against_fake_server():
    """The real library, a fake OpenAI server, native JSON schema -> typed object."""
    route = chat_route('{"name": "Ed", "age": 7}')
    with FakeJsonServer({("POST", "/v1/chat/completions"): route}) as server:
        adapter = PydanticAIAdapter()
        adapter.initialize({"base_url": server.url, "model": "m", "output_type": Person,
                            "instructions": "Reply with the person."})
        out = adapter.execute({"input": "Who?"})
    assert out["output"].model_dump() == {"name": "Ed", "age": 7}


@PYDANTIC_AI
def test_pydantic_ai_rejects_unknown_output_mode():
    """A misspelt output_mode is reported, not ignored."""
    with pytest.raises(FrameworkError):
        PydanticAIAdapter().initialize({"base_url": "http://x", "model": "m",
                                        "output_type": Person, "output_mode": "magic"})
