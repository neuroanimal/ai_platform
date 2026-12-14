"""Griptape adapter.

Configuration: ``structure`` - a Griptape ``Agent``, ``Pipeline`` or
``Workflow``. ``execute({"input": "..."})`` calls ``structure.run(input)``;
``output`` is ``structure.output.value`` (the last task's output artifact).

Verified against griptape 1.14.0 on 2026-12-14 (.venv.ai313): a real agent on a local Ollama
(qwen2.5:3b, OpenAI-compatible endpoint) answered through ``execute``; see
``test/functional/integration_test/``. Unit tests also drive it with a
stand-in object. Previously a stub echoing the task; the class name and the
FrameworkAdapter methods are unchanged.
"""

from typing import Any, Dict

from ai_platform.common.framework.framework_support import (
    FrameworkBase,
    task_input,
)


class GriptapeAdapter(FrameworkBase):
    """Runs a Griptape structure."""

    FRAMEWORK = "Griptape"

    def _run(self, task: Dict[str, Any]):
        target = self._needs('structure', 'a griptape Agent, Pipeline or Workflow')
        value = task_input(task)
        result = target.run(*(value if isinstance(value, (list, tuple)) else [value]))
        artifact = getattr(result, "output", None) or getattr(target, "output", None)
        return getattr(artifact, "value", artifact), result
