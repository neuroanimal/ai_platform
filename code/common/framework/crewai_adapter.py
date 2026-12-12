"""CrewAI adapter.

Configuration: ``crew`` - a ``crewai.Crew`` built with CrewAI's API (agents,
tasks, process). ``execute({"input": {...}})`` calls
``crew.kickoff(inputs=input)``; ``output`` is ``CrewOutput.raw``.

Still not verified against a real CrewAI on 2026-12-13: ``pip install crewai``
conflicts with the Back-End constraints of ``.venv.ai313`` (crewai needs
``json5~=0.10.0``), so it was skipped; unit tests drive it with a stand-in
object. Previously a stub echoing the task; the class name and the
FrameworkAdapter methods are unchanged.
"""

from typing import Any, Dict

from ai_platform.common.framework.framework_support import (
    FrameworkBase,
    task_input,
)


class CrewAIAdapter(FrameworkBase):
    """Runs a CrewAI crew."""

    FRAMEWORK = "CrewAI"

    def _run(self, task: Dict[str, Any]):
        target = self._needs('crew', 'a crewai.Crew')
        value = task_input(task)
        result = target.kickoff(inputs=value if isinstance(value, dict) else {"input": value})
        return getattr(result, "raw", str(result)), result
