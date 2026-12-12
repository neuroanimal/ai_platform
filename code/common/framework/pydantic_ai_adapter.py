"""PydanticAI adapter (https://ai.pydantic.dev).

An agent whose result is a validated pydantic object. Two ways to configure it:

- ``agent``: a PydanticAI ``Agent`` already built with the framework's own API;
- or the simple case, built here from a platform LLM adapter (``llm``, an
  initialized adapter such as ``OllamaAdapter``) or ``base_url`` + ``model``,
  talking to any OpenAI-compatible server (Ollama ``/v1``) through
  ``OpenAIChatModel`` / ``OpenAIProvider``. Then ``output_type`` (a pydantic
  model, default ``str``) and optionally ``instructions`` are used.

``output_mode`` selects how a typed answer is requested: ``"native"``
(default - the server enforces the JSON schema; verified with Ollama on
qwen2.5:3b and gemma3:4b), ``"prompted"`` (the schema goes into the prompt and
the JSON is parsed; qwen2.5:3b and gemma3:4b failed with it, llama3.1:8b
worked) or ``"tool"`` (function calling, needs a model that supports tools;
failed on those two small models).

``execute({"input": "prompt"})`` returns ``output`` = the typed result
(``result.output``), ``raw`` = PydanticAI's run result (usage, messages).
"""

from typing import Any, Dict

from ai_platform.common.framework.framework_support import (
    FrameworkBase,
    FrameworkError,
    require_module,
    task_input,
)


class PydanticAIAdapter(FrameworkBase):  # pylint: disable=too-few-public-methods
    """Runs a PydanticAI agent with a typed result."""

    FRAMEWORK = "PydanticAI"

    def __init__(self):
        super().__init__()
        self._agent: Any = None

    def _setup(self, config: Dict[str, Any]) -> None:
        """Use the given agent or build one against an OpenAI-compatible server."""
        if config.get("agent") is not None:
            self._agent = config["agent"]
            return
        pai = require_module("pydantic_ai", "pydantic-ai-slim")
        models = require_module("pydantic_ai.models.openai", "pydantic-ai-slim")
        providers = require_module("pydantic_ai.providers.openai", "pydantic-ai-slim")
        llm = config.get("llm")
        base_url = config.get("base_url") or getattr(llm, "base_url", None)
        model = config.get("model") or getattr(llm, "model", None)
        if not base_url or not model:
            raise FrameworkError("PydanticAIAdapter needs config['agent'], or config['llm'] "
                                 "(initialized adapter), or config['base_url'] and config['model']")
        prefix = getattr(llm, "api_prefix", "/v1") if llm is not None else "/v1"
        base_url = base_url.rstrip("/")
        if prefix and not base_url.endswith(prefix):
            base_url += prefix
        chat_model = models.OpenAIChatModel(
            model, provider=providers.OpenAIProvider(
                base_url=base_url, api_key=config.get("api_key") or "not-needed"))
        output_type = config.get("output_type", str)
        mode = config.get("output_mode", "native")
        if output_type is not str and mode != "tool":
            wrappers = {"prompted": pai.PromptedOutput, "native": pai.NativeOutput}
            if mode not in wrappers:
                raise FrameworkError(f"output_mode must be prompted, native or tool, not {mode!r}")
            output_type = wrappers[mode](output_type)
        settings = {k: config[k] for k in ("temperature", "max_tokens", "seed") if k in config}
        self._agent = pai.Agent(chat_model, output_type=output_type,
                                instructions=config.get("instructions"),
                                retries=int(config.get("retries", 2)),
                                model_settings=settings or None)

    def _run(self, task: Dict[str, Any]):
        result = self._agent.run_sync(task_input(task), **task.get("kwargs", {}))
        return result.output, result
