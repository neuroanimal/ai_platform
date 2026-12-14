"""Langroid adapter.

Configuration: ``task`` - a ``langroid.Task`` wrapping a ``ChatAgent``.
``execute({"input": "...", "turns": n})`` calls ``task.run(input, turns=n)``
(default ``turns`` -1 = until done); ``output`` is the final message content.

Verified against langroid 0.71.1 on 2026-12-14 (.venv.ai-free; not installable in .venv.ai313 - needs faker<19 against the Back-End pin): a real agent on a local Ollama
(qwen2.5:3b, OpenAI-compatible endpoint) answered through ``execute``; see
``test/functional/integration_test/``. Use ``Task(agent, interactive=False, single_round=True)`` with ``turns`` 2. Unit tests also drive it with a
stand-in object. Previously a stub echoing the task; the class name and the
FrameworkAdapter methods are unchanged.
"""

from typing import Any, Dict

from ai_platform.common.framework.framework_support import (
    FrameworkBase,
    task_input,
)


class LangroidAdapter(FrameworkBase):
    """Runs a Langroid task."""

    FRAMEWORK = "Langroid"

    def _run(self, task: Dict[str, Any]):
        target = self._needs('task', 'a langroid.Task')
        result = target.run(task_input(task), turns=int(task.get("turns", -1)))
        return getattr(result, "content", result), result
