"""Google Agent Development Kit adapter (``google-adk``, https://google.github.io/adk-docs).

Two ways to configure it:

- ``agent``: a ``google.adk.agents.BaseAgent`` (``LlmAgent``, ``SequentialAgent``,
  ...) built with ADK's own API;
- or the simple case, built here: ``model`` + ``api_base`` of a local server
  (e.g. ``model="ollama_chat/qwen2.5:0.5b"``, ``api_base="http://127.0.0.1:11434"``)
  routed through ADK's ``LiteLlm`` wrapper, with optional ``instructions`` and
  ``name``. A plain Gemini name such as ``gemini-2.0-flash`` is passed to ADK
  as it is (needs Google credentials).

``execute({"input": "prompt"})`` runs the agent in an ``InMemoryRunner`` (one
new session per call, or ``task["session_id"]`` to continue) and returns
``output`` = the text of the final response event, ``raw`` = the list of all
events. ADK's API is async; it is driven with ``asyncio.run``, so the adapter
cannot be called from inside a running event loop.

Verified against google-adk 1.10.0 on 2026-12-13 with Ollama (qwen2.5:0.5b).
"""

import asyncio
import uuid
from typing import Any, Dict

from ai_platform.common.framework.framework_support import (
    FrameworkBase,
    FrameworkError,
    require_module,
    task_input,
)

_USER_ID = "ai_platform"


class GoogleADKAdapter(FrameworkBase):  # pylint: disable=too-few-public-methods
    """Runs a Google ADK agent."""

    FRAMEWORK = "GoogleADK"

    def __init__(self):
        super().__init__()
        self._agent: Any = None
        self._runner: Any = None

    def _setup(self, config: Dict[str, Any]) -> None:
        """Use the given agent or build an ``LlmAgent``; create the runner."""
        agents = require_module("google.adk.agents", "google-adk")
        runners = require_module("google.adk.runners", "google-adk")
        if config.get("agent") is not None:
            self._agent = config["agent"]
        else:
            model = config.get("model")
            if not model:
                raise FrameworkError("GoogleADKAdapter needs config['agent'] or config['model']")
            if config.get("api_base"):
                lite = require_module("google.adk.models.lite_llm", "google-adk litellm")
                model = lite.LiteLlm(model=model, api_base=config["api_base"])
            self._agent = agents.LlmAgent(
                name=config.get("name", "assistant"), model=model,
                instruction=config.get("instructions", "You are a helpful assistant."))
        self._runner = runners.InMemoryRunner(agent=self._agent,
                                              app_name=config.get("app_name", "ai_platform"))

    async def _run_async(self, text: str, session_id: str):
        """Send ``text`` to the runner; return (final text, events)."""
        types = require_module("google.genai.types", "google-genai")
        service = self._runner.session_service
        if await service.get_session(app_name=self._runner.app_name, user_id=_USER_ID,
                                     session_id=session_id) is None:
            await service.create_session(app_name=self._runner.app_name, user_id=_USER_ID,
                                         session_id=session_id)
        message = types.Content(role="user", parts=[types.Part(text=text)])
        events, answer = [], ""
        async for event in self._runner.run_async(user_id=_USER_ID, session_id=session_id,
                                                  new_message=message):
            events.append(event)
            if event.is_final_response() and event.content and event.content.parts:
                answer = "".join(part.text or "" for part in event.content.parts)
        return answer, events

    def _run(self, task: Dict[str, Any]):
        value = task_input(task)
        session_id = task.get("session_id") or uuid.uuid4().hex
        return asyncio.run(self._run_async(str(value), session_id))
