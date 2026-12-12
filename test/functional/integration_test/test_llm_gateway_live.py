# pylint: disable=import-error,no-name-in-module
"""Live tests of the LiteLLM adapter, ``structured_output`` and the PydanticAI
adapter against a local Ollama. Skipped when Ollama or the model is missing.

    AI_PLATFORM_OLLAMA_URL    default http://127.0.0.1:11434
    AI_PLATFORM_OLLAMA_MODEL  default qwen2.5:0.5b  (typed-output tests use
                              AI_PLATFORM_OLLAMA_STRUCTURED_MODEL, default qwen2.5:3b)
"""

import importlib.util
import os

import pytest
from pydantic import BaseModel

from ai_platform.common.framework.pydantic_ai_adapter import PydanticAIAdapter
from ai_platform.common.llm.litellm_adapter import LiteLLMAdapter
from ai_platform.common.llm.ollama_adapter import OllamaAdapter
from ai_platform.common.llm.structured_output import structured_output

URL = os.environ.get("AI_PLATFORM_OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("AI_PLATFORM_OLLAMA_MODEL", "qwen2.5:0.5b")
STRUCTURED_MODEL = os.environ.get("AI_PLATFORM_OLLAMA_STRUCTURED_MODEL", "qwen2.5:3b")


class City(BaseModel):
    """Typed answer."""

    name: str
    country: str


def require_model(model):
    """Skip unless Ollama runs and serves ``model``."""
    probe = OllamaAdapter()
    probe.initialize({"base_url": URL, "model": model})
    health = probe.health()
    if not health["reachable"]:
        pytest.skip(f"Ollama not running at {URL}")
    if model not in health["models"]:
        pytest.skip(f"model {model!r} not installed in Ollama")
    return probe


def test_litellm_ollama_chat():
    """LiteLLM routes ``ollama/<model>`` to the local server."""
    if not importlib.util.find_spec("litellm"):
        pytest.skip("litellm not installed")
    require_model(MODEL)
    adapter = LiteLLMAdapter()
    adapter.initialize({"model": f"ollama/{MODEL}", "api_base": URL, "temperature": 0,
                        "max_tokens": 32, "timeout": 300})
    result = adapter.chat_completion([{"role": "user", "content": "Say hello in one word."}])
    assert result.text.strip()


def test_structured_output_live():
    """Instructor against Ollama /v1 returns a validated object."""
    if not importlib.util.find_spec("instructor"):
        pytest.skip("instructor not installed")
    llm = require_model(STRUCTURED_MODEL)
    city = structured_output(llm, None, City, "What is the capital of France? "
                             "Give the city name and the country.", temperature=0, max_retries=3)
    assert "paris" in city.name.lower() and "france" in city.country.lower()


def test_pydantic_ai_live():
    """A PydanticAI agent with a typed result against Ollama /v1."""
    if not importlib.util.find_spec("pydantic_ai"):
        pytest.skip("pydantic-ai not installed")
    llm = require_model(STRUCTURED_MODEL)
    adapter = PydanticAIAdapter()
    adapter.initialize({"llm": llm, "output_type": City, "temperature": 0,
                        "instructions": "Answer with the city and its country."})
    out = adapter.execute({"input": "What is the capital of Poland?"})
    assert "warsaw" in out["output"].name.lower()
