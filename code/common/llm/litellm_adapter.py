"""
LiteLLM adapter (https://github.com/BerriAI/litellm).

LiteLLM is a gateway library: one ``completion()`` call for 100+ providers,
chosen by the prefix of the model name - ``ollama/qwen2.5:0.5b``,
``openai/gpt-4o-mini``, ``anthropic/claude-...``, ``gemini/...``. Use this
adapter when the provider should be a string in a config file; the adapters
next to it are the choice when one provider is wanted without the dependency.

Configuration keys accepted by ``initialize()``:

    model         LiteLLM model name with provider prefix, e.g. "ollama/qwen2.5:0.5b"
    api_base      server root, e.g. "http://127.0.0.1:11434" (Ollama's default is
                  used by LiteLLM itself when the key is absent)
    api_key       secret; prefer api_key_env over inlining it
    api_key_env   name of the environment variable holding the key
    timeout       seconds per request, default 300
    num_retries   LiteLLM's own retries on transient errors, default 0
    temperature, max_tokens   defaults for every call
    completion_fn replacement for ``litellm.completion`` (tests, custom routing)
    base_url      alias of ``api_base`` (the chat service and the benchmark CLI pass
                  ``base_url`` to every provider); an empty value is ignored
    models        list of model names offered by ``list_models()``; when absent the
                  comma-separated environment variable ``AIP_LITELLM_MODELS`` is used
                  (LiteLLM cannot list models of a gateway, so they are configured)

Every other keyword argument of ``chat()`` / ``chat_completion()`` is passed
to ``litellm.completion`` unchanged. ``litellm`` is imported on first use, so
a missing package raises ``LLMConfigurationError`` naming it.
"""

import importlib
import os
import time
from typing import Any, Callable, Dict, Iterator, List, Optional

from ai_platform.common.llm.base import LLMAdapter
from ai_platform.common.llm.chat_result import ChatResult, StreamChunk
from ai_platform.common.llm.llm_exception import (
    LLMConfigurationError,
    LLMConnectionError,
    LLMNotInitializedError,
    LLMRequestError,
    LLMResponseError,
)
from ai_platform.common.llm.openai_compatible_adapter import parse_tool_calls


def _as_dict(value: Any) -> Any:
    """LiteLLM answers are pydantic objects; return a plain dict/list/scalar."""
    if hasattr(value, "model_dump"):
        return value.model_dump()
    return value


class LiteLLMAdapter(LLMAdapter):  # pylint: disable=too-many-instance-attributes
    """Chat completion through the LiteLLM gateway."""

    PROVIDER = "litellm"
    DEFAULT_TIMEOUT = 300.0

    def __init__(self) -> None:
        self.initialized = False
        self.model: Optional[str] = None
        self.default_params: Dict[str, Any] = {}
        self._models: List[str] = []
        self._completion: Optional[Callable[..., Any]] = None

    def initialize(self, config: Dict[str, Any]) -> None:
        """Validate the configuration and resolve ``litellm.completion``.

        No request is sent here, so initialization works offline.
        """
        config = dict(config or {})
        self.model = config.get("model")
        if not self.model:
            raise LLMConfigurationError(f"{self.PROVIDER}: 'model' is required "
                                        "(e.g. 'ollama/qwen2.5:0.5b')")
        self.default_params = {key: config[key] for key in
                               ("temperature", "max_tokens", "api_base")
                               if key in config}
        if "api_base" not in self.default_params and config.get("base_url"):
            self.default_params["api_base"] = config["base_url"]
        configured = config.get("models")
        if configured is None:
            configured = os.environ.get("AIP_LITELLM_MODELS", "").split(",")
        self._models = [m.strip() for m in configured if str(m).strip()]
        self.default_params["timeout"] = float(config.get("timeout", self.DEFAULT_TIMEOUT))
        self.default_params["num_retries"] = int(config.get("num_retries", 0))
        api_key = config.get("api_key") or (
            os.environ.get(config["api_key_env"]) if config.get("api_key_env") else None)
        if api_key:
            self.default_params["api_key"] = api_key
        self._completion = config.get("completion_fn") or self._import_completion()
        self.initialized = True

    def shutdown(self) -> None:
        """Drop the completion function; initialize again before use."""
        self._completion = None
        self.initialized = False

    def generate(self, prompt: str, **kwargs) -> str:
        """Single-turn completion of ``prompt``; returns the answer text."""
        return self.chat([{"role": "user", "content": prompt}], **kwargs)

    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Multi-turn completion; returns the answer text."""
        return self.chat_completion(messages, **kwargs).text

    def chat_completion(self, messages: List[Dict[str, str]], allow_empty: bool = False,
                        **kwargs) -> ChatResult:
        """Run one completion and return text plus metadata (see ``ChatResult``)."""
        if not self.initialized or self._completion is None:
            raise LLMNotInitializedError(type(self).__name__)
        if not isinstance(messages, list) or not messages:
            raise LLMConfigurationError("messages must be a non-empty list")
        params = {**self.default_params, **kwargs}
        model = params.pop("model", self.model)
        started = time.monotonic()
        try:
            response = self._completion(model=model, messages=messages, **params)
        except LLMConfigurationError:
            raise
        except Exception as exc:  # pylint: disable=broad-exception-caught
            raise self._translate(exc) from exc
        return self._parse(_as_dict(response), model, time.monotonic() - started, allow_empty)

    def list_models(self) -> List[str]:
        """Models offered by this gateway: the configured ones (see ``models`` above)."""
        return list(self._models)

    def stream_chat(self, messages: List[Dict[str, str]], **kwargs) -> Iterator[StreamChunk]:
        """Stream one completion (``litellm.completion(stream=True)``) as ``StreamChunk``s.

        The last chunk carries ``finish_reason`` and, when the provider sends it, ``usage``.
        """
        if not self.initialized or self._completion is None:
            raise LLMNotInitializedError(type(self).__name__)
        if not isinstance(messages, list) or not messages:
            raise LLMConfigurationError("messages must be a non-empty list")
        params = {**self.default_params, **kwargs}
        model = params.pop("model", self.model)
        params.setdefault("stream_options", {"include_usage": True})
        try:
            for part in self._completion(model=model, messages=messages, stream=True, **params):
                data = _as_dict(part)
                choices = data.get("choices") or []
                delta = (choices[0].get("delta") or {}) if choices else {}
                yield StreamChunk(
                    delta.get("content") or "",
                    choices[0].get("finish_reason") if choices else None,
                    data.get("usage") or {},
                    delta.get("reasoning_content") or delta.get("reasoning") or "")
        except LLMConfigurationError:
            raise
        except Exception as exc:  # pylint: disable=broad-exception-caught
            raise self._translate(exc) from exc

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    def _import_completion(self) -> Callable[..., Any]:
        try:
            return importlib.import_module("litellm").completion
        except ImportError as exc:
            raise LLMConfigurationError(f"{self.PROVIDER}: requires: pip install litellm") from exc

    def _translate(self, exc: Exception) -> Exception:
        """Map LiteLLM's exception classes (OpenAI-style) onto the platform's."""
        name = type(exc).__name__
        status = getattr(exc, "status_code", None)
        if name in ("APIConnectionError", "Timeout", "APITimeoutError", "ServiceUnavailableError"):
            return LLMConnectionError(f"{self.PROVIDER}: {exc}")
        if status is not None:
            return LLMRequestError(f"{self.PROVIDER}: {exc}", status)
        return LLMRequestError(f"{self.PROVIDER}: {name}: {exc}", 0)

    def _parse(self, data: Any, model: str, elapsed: float, allow_empty: bool) -> ChatResult:
        try:
            choice = data["choices"][0]
            message = choice["message"]
            text = message.get("content") or ""
            reasoning = message.get("reasoning_content") or message.get("reasoning") or ""
            tool_calls = parse_tool_calls(message.get("tool_calls") or [])
        except (KeyError, IndexError, TypeError, AttributeError) as exc:
            raise LLMResponseError(
                f"{self.PROVIDER}: unexpected response shape: {str(data)[:300]}") from exc
        if not allow_empty and not text.strip() and not tool_calls:
            raise LLMResponseError(f"{self.PROVIDER}: model {model!r} returned an empty answer")
        return ChatResult(text=text, model=data.get("model") or model,
                          finish_reason=choice.get("finish_reason"),
                          usage=data.get("usage") or {}, elapsed_seconds=elapsed,
                          raw=data, tool_calls=tool_calls, reasoning=reasoning)
