"""
Typed answers from a model: ``structured_output(...)`` returns a validated
pydantic object instead of text.

Built on Instructor (https://python.useinstructor.com): the answer is requested
as JSON, validated against the pydantic model, and when validation fails the
error is sent back to the model and the request repeated (``max_retries``).
Works against any OpenAI-compatible endpoint - Ollama's ``/v1``, LocalAI,
vLLM, hosted providers.

``llm_or_base_url`` is either a base URL (``"http://127.0.0.1:11434"``) or an
initialized platform adapter (``OllamaAdapter`` ...), from which the URL, the
API prefix and the model are taken; ``model`` may then be left empty.

Small local models often cannot call tools, so the default mode is
``Mode.JSON`` (the schema goes into the request and the answer is parsed);
pass ``mode=instructor.Mode.TOOLS`` for models that support function calling.

``instructor`` and ``openai`` are imported on first use.
"""

import importlib
from typing import Any, Optional, Type, TypeVar, Union

from ai_platform.common.llm.llm_exception import LLMConfigurationError, LLMError, LLMResponseError

T = TypeVar("T")


def _resolve_endpoint(llm_or_base_url: Union[str, Any], model: Optional[str]):
    """Return (base_url_with_prefix, model, api_key) from a URL or an adapter."""
    if isinstance(llm_or_base_url, str):
        base, prefix, key = llm_or_base_url.rstrip("/"), "/v1", None
    else:
        base = getattr(llm_or_base_url, "base_url", None)
        if not base or not getattr(llm_or_base_url, "initialized", True):
            raise LLMConfigurationError("structured_output: the adapter is not initialized "
                                        "or has no base_url")
        prefix = getattr(llm_or_base_url, "api_prefix", "/v1")
        model = model or getattr(llm_or_base_url, "model", None)
        # Authorization header of the adapter's client, if it was configured with a key.
        headers = getattr(getattr(llm_or_base_url, "_client", None), "headers", None) or {}
        key = str(headers.get("Authorization", "")).removeprefix("Bearer ") or None
    if prefix and base.endswith(prefix):
        prefix = ""
    if not model:
        raise LLMConfigurationError("structured_output: 'model' is required")
    return base + prefix, model, key


def structured_output(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    llm_or_base_url: Union[str, Any],
    model: Optional[str],
    pydantic_model: Type[T],
    prompt: str,
    *,
    system: Optional[str] = None,
    max_retries: int = 3,
    mode: Any = None,
    timeout: float = 300.0,
    api_key: Optional[str] = None,
    client: Any = None,
    **params: Any,
) -> T:
    """Ask the model ``prompt`` and return an instance of ``pydantic_model``.

    ``max_retries`` is the number of re-asks after a validation error (Instructor
    feeds the error back to the model). ``client`` replaces the Instructor client
    (tests); ``params`` (``temperature``, ``max_tokens``, ``seed`` ...) go into the
    request. Raises ``LLMResponseError`` when no valid answer came within the
    retries and ``LLMError`` subclasses for configuration problems.
    """
    base_url, model_name, adapter_key = _resolve_endpoint(llm_or_base_url, model)
    if client is None:
        try:
            instructor = importlib.import_module("instructor")
            openai = importlib.import_module("openai")
        except ImportError as exc:
            raise LLMConfigurationError(
                "structured_output requires: pip install instructor openai") from exc
        client = instructor.from_openai(
            openai.OpenAI(base_url=base_url, api_key=api_key or adapter_key or "not-needed",
                          timeout=timeout, max_retries=0),
            mode=mode if mode is not None else instructor.Mode.JSON)
    messages = ([{"role": "system", "content": system}] if system else [])
    messages.append({"role": "user", "content": prompt})
    try:
        return client.chat.completions.create(model=model_name, response_model=pydantic_model,
                                              messages=messages, max_retries=max_retries,
                                              **params)
    except LLMError:
        raise
    except Exception as exc:  # pylint: disable=broad-exception-caught
        name = type(exc).__name__
        if name == "InstructorRetryException" or "validation" in name.lower():
            raise LLMResponseError(
                f"structured_output: no valid {pydantic_model.__name__} after "
                f"{max_retries} retries: {exc}") from exc
        raise LLMResponseError(f"structured_output: {name}: {exc}") from exc
