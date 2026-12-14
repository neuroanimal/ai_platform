"""Haystack adapter.

Configuration: ``pipeline`` - a Haystack 2.x ``Pipeline`` (components
connected with Haystack's API). ``execute({"input": {component: {param: value}}})``
calls ``pipeline.run(input)``; ``output`` is the result dict.
(For retrieval-augmented QA see ``common/rag/haystack_rag_adapter.py``.)

Verified against haystack-ai 3.2.0 on 2026-12-14 (.venv.ai313): a real agent on a local Ollama
(qwen2.5:3b, OpenAI-compatible endpoint) answered through ``execute``; see
``test/functional/integration_test/``. The result dict is returned as is (replies are ``ChatMessage`` objects). Unit tests also drive it with a
stand-in object. Previously a stub echoing the task; the class name and the
FrameworkAdapter methods are unchanged.
"""

from typing import Any, Dict

from ai_platform.common.framework.framework_support import (
    FrameworkBase,
    task_input,
)


class HaystackAdapter(FrameworkBase):
    """Runs a Haystack pipeline."""

    FRAMEWORK = "Haystack"

    def _run(self, task: Dict[str, Any]):
        target = self._needs('pipeline', 'a haystack.Pipeline')
        result = target.run(task_input(task))
        return result, result
