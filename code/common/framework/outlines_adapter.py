"""Outlines adapter.

Structured generation: Configuration: ``generator`` - an Outlines callable
that produces output constrained to a type/JSON schema (e.g. built with
``outlines.Generator(model, MySchema)`` in Outlines 1.x). ``execute({"input":
"prompt", "kwargs": {...}})`` calls ``generator(input, **kwargs)``;
``output`` is the (parsed) structured result.

Verified against outlines 1.3.3 on 2026-12-14 (.venv.ai313): a real agent on a local Ollama
(qwen2.5:3b, OpenAI-compatible endpoint) answered through ``execute``; see
``test/functional/integration_test/``. Note: with ``outlines.Generator(model, PydanticModel)`` on an Ollama model ``output`` is the JSON *string* (parse it with ``json.loads`` or ``Model.model_validate_json``), not a parsed object; ``kwargs`` go to the model, e.g. ``{"options": {...}}`` for Ollama. Unit tests also drive it with a
stand-in object. Previously a stub echoing the task; the class name and the
FrameworkAdapter methods are unchanged.
"""

from typing import Any, Dict

from ai_platform.common.framework.framework_support import (
    FrameworkBase,
    task_input,
)


class OutlinesAdapter(FrameworkBase):
    """Runs a Outlines generator."""

    FRAMEWORK = "Outlines"

    def _run(self, task: Dict[str, Any]):
        target = self._needs('generator', 'an Outlines generator / model call')
        result = target(task_input(task), **task.get("kwargs", {}))
        return result, result
