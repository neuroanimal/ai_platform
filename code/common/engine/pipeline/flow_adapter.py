"""
Local orchestration of ai_platform steps with Prefect (no server, no cloud).

A step is a plain callable. ``PrefectFlowAdapter.run`` wires the steps into a
Prefect ``Flow`` and executes it in process (``flow.run()``), so each step becomes
a task with its own state, retries and a result. Steps are chained linearly: step
N receives the result of step N-1, the first step receives the ``initial`` value.
Prefect is imported on first use, so importing this module stays cheap. Both Prefect 3
(``.venv.ai-free``, functional ``@flow`` / ``@task`` API, ephemeral local API) and Prefect 1.x
(``.venv.ai313``, ``Flow`` / ``FunctionTask``) are supported; the adapter branches on the
installed major version and returns the same ``FlowRunResult``.
"""
# pylint: disable=too-few-public-methods
import importlib
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

Step = Tuple[str, Callable[[Any], Any]]


@dataclass
class FlowRunResult:
    """Outcome of one local flow run: success flag, per step state and result."""

    success: bool
    results: Dict[str, Any] = field(default_factory=dict)
    states: Dict[str, str] = field(default_factory=dict)
    final: Any = None


class PrefectFlowAdapter:
    """Run a chain of named steps as a Prefect flow, locally."""

    def __init__(self, name: str = "ai-platform-flow") -> None:
        """Remember the flow name."""
        self.name = name

    @staticmethod
    def _prefect():
        """Import prefect or raise ImportError naming the package to install."""
        try:
            return importlib.import_module("prefect")
        except ImportError as exc:
            raise ImportError("prefect required (pip install prefect)") from exc

    def run(self, steps: Sequence[Step], initial: Any = None,
            max_retries: int = 0) -> FlowRunResult:
        """Execute ``steps`` in order; ``initial`` feeds the first one.

        A failing step marks its downstream steps as not run; the exception is not
        raised, it is visible in ``states`` and ``success`` is False.
        """
        if not steps:
            raise ValueError("at least one step is required")
        names = [name for name, _ in steps]
        if len(set(names)) != len(names):
            raise ValueError("step names must be unique")
        prefect = self._prefect()
        major = int(str(getattr(prefect, "__version__", "1")).split(".", maxsplit=1)[0])
        if major >= 2:
            return self._run_v3(prefect, steps, initial, max_retries)
        return self._run_v1(prefect, steps, initial, max_retries)

    def _run_v3(self, prefect, steps: Sequence[Step], initial: Any,
                max_retries: int) -> FlowRunResult:
        """Prefect 2/3: one ``@task`` per step inside one ``@flow``; failures stay in the states."""
        result = FlowRunResult(success=True)

        def chain() -> None:
            previous = initial
            failed = False
            for name, func in steps:
                if failed:
                    # a failed upstream step: downstream steps are not run (as in Prefect 1)
                    result.states[name] = "TriggerFailed"
                    continue
                task = prefect.task(func, name=name, retries=max_retries, retry_delay_seconds=0)
                state = task(previous, return_state=True)
                # "Completed", "Failed", ...: Prefect 3 has one State class, so use its name
                result.states[name] = state.name
                if state.is_completed():
                    previous = state.result()
                    result.results[name] = previous
                    result.final = previous
                else:
                    failed = True
                    result.success = False
                    result.final = None

        prefect.flow(name=self.name, log_prints=False)(chain)()
        return result

    def _run_v1(self, prefect, steps: Sequence[Step], initial: Any,
                max_retries: int) -> FlowRunResult:
        """Prefect 1.x: wire the steps into a ``Flow`` and run it in process."""
        names = [name for name, _ in steps]
        flow = prefect.Flow(self.name)
        previous: Optional[Any] = None
        tasks: List[Any] = []
        with flow:
            for index, (name, func) in enumerate(steps):
                task = prefect.tasks.core.function.FunctionTask(
                    func, name=name, max_retries=max_retries, retry_delay=None)
                if index == 0:
                    previous = task(initial)
                else:
                    previous = task(previous)
                tasks.append(previous)
        state = flow.run()
        result = FlowRunResult(success=state.is_successful())
        for name, task in zip(names, tasks):
            task_state = state.result[task]
            result.states[name] = type(task_state).__name__
            if task_state.is_successful():
                result.results[name] = task_state.result
        if tasks and state.result[tasks[-1]].is_successful():
            result.final = state.result[tasks[-1]].result
        return result
