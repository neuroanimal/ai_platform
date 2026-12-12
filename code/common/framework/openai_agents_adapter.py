"""OpenAI Agents SDK adapter (``openai-agents``, https://openai.github.io/openai-agents-python).

Two ways to configure it:

- ``agent``: an ``agents.Agent`` already built with the SDK's own API (tools,
  handoffs, guardrails ...);
- or the simple case, built here: ``base_url`` + ``model`` (and optionally
  ``instructions``, ``name``, ``api_key``) of any OpenAI-compatible server such as
  Ollama ``/v1``. The agent then uses ``OpenAIChatCompletionsModel``, because
  the SDK's default Responses API is not served by Ollama.

Tracing to platform.openai.com is switched off unless ``tracing`` is true,
so a local run never sends anything to OpenAI.

``execute({"input": "prompt"})`` runs ``Runner.run_sync``; ``output`` is
``result.final_output``, ``raw`` the SDK's ``RunResult``. ``task["max_turns"]``
is passed on.

Verified against openai-agents 0.27.0 on 2026-12-13 with Ollama (qwen2.5:0.5b).
"""

from typing import Any, Dict

from ai_platform.common.framework.framework_support import (
    FrameworkBase,
    FrameworkError,
    require_module,
    task_input,
)


class OpenAIAgentsAdapter(FrameworkBase):  # pylint: disable=too-few-public-methods
    """Runs an OpenAI Agents SDK agent."""

    FRAMEWORK = "OpenAIAgents"

    def __init__(self):
        super().__init__()
        self._agent: Any = None
        self._agents: Any = None

    def _setup(self, config: Dict[str, Any]) -> None:
        """Use the given agent or build one against an OpenAI-compatible server."""
        self._agents = require_module("agents", "openai-agents")
        if not config.get("tracing", False):
            self._agents.set_tracing_disabled(True)
        if config.get("agent") is not None:
            self._agent = config["agent"]
            return
        base_url, model = config.get("base_url"), config.get("model")
        if not base_url or not model:
            raise FrameworkError("OpenAIAgentsAdapter needs config['agent'], "
                                 "or config['base_url'] and config['model']")
        openai = require_module("openai", "openai")
        base_url = base_url.rstrip("/")
        if not base_url.endswith("/v1"):
            base_url += "/v1"
        client = openai.AsyncOpenAI(base_url=base_url,
                                    api_key=config.get("api_key") or "not-needed")
        chat_model = self._agents.OpenAIChatCompletionsModel(model=model, openai_client=client)
        settings = {k: config[k] for k in ("temperature", "max_tokens", "seed") if k in config}
        self._agent = self._agents.Agent(
            name=config.get("name", "assistant"),
            instructions=config.get("instructions", "You are a helpful assistant."),
            model=chat_model,
            model_settings=self._agents.ModelSettings(**settings))

    def _run(self, task: Dict[str, Any]):
        extra = {"max_turns": task["max_turns"]} if "max_turns" in task else {}
        result = self._agents.Runner.run_sync(self._agent, task_input(task), **extra)
        return result.final_output, result
