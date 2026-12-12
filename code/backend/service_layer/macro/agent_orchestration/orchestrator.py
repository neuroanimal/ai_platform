"""
Orchestrator v0: a planner model writes a short plan, the steps run one
after another, each with the model chosen for its kind of work.

One ``run(question)``:

1. **plan** - the planner (``model_for("tools", question)``: planning is a
   structured reply, the job the tool-use scores measure; with ``"chat"``
   the router picked bielik-4.5b q8 for English, which broke the JSON keys
   in 4 of 11 plans on 2026-11-30) gets
   ``plan.planner_prompt`` and the question; its reply goes through
   ``plan.parse_plan`` (never fails: an unusable reply becomes "search the
   question, then answer", recorded as ``plan_source = "fallback"``);
2. **search** steps - ``rag.retrieve(input, top_k)`` with the score floor,
   done by code; passages are collected across searches without duplicates;
3. **calculate** steps - a ``ToolAgent`` with only the calculator, on the
   model for ``"tools"``, given the passages and the results so far; its
   answer becomes a note for the next steps;
4. **answer** - the model for ``"documents"`` (``"chat"`` when nothing was
   found) gets the RAG system prompt with the passages, plus the notes.

``model_for(kind, text)`` returns ``(model name, llm adapter)``; a fixed model
for every kind is ``single_model(name, llm)``, the router is wrapped by the
caller (the benchmark caches one adapter per routed model).

Bounded like the agent loop: ``max_seconds`` of wall time for the whole run
(every model call is guarded with the remaining time and loop detection), so
a run that runs out of time stops with ``stop_reason = "time_limit"`` and
answers with what it has. Every step is recorded with its model, seconds,
input and output, so a run can be inspected afterwards.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from ai_platform.backend.domain_layer.business_logic.agent_orchestration.plan import (
    MAX_STEPS,
    Plan,
    PlanStep,
    parse_plan,
    planner_prompt,
)
from ai_platform.backend.service_layer.macro.chat.chat_service import (
    RAG_SYSTEM,
    rag_system_prompt,
    split_by_score,
)
from ai_platform.common.agent.agent_loop import ToolAgent
from ai_platform.common.agent.builtin_tools import CALCULATOR
from ai_platform.common.agent.tool import ToolRegistry
from ai_platform.common.llm.generation_guard import LOOP_REPEATS, guarded_chat
from ai_platform.common.llm.llm_exception import LLMError

ModelFor = Callable[[str, str], Tuple[str, Any]]

CALCULATE_SYSTEM = ("You compute exactly. Use the calculator tool for the arithmetic. Reply with "
                    "the result and one short line saying how it was obtained.")
NOTES_HEADER = "\n\nIntermediate results (computed exactly, use them):\n"


def single_model(name: str, llm) -> ModelFor:
    """``model_for`` that uses one model for every kind of step."""
    return lambda kind, text: (name, llm)


@dataclass
class OrchestratorStep:  # pylint: disable=too-many-instance-attributes
    """One executed step."""

    kind: str
    input: str
    model: str = ""
    output: str = ""
    seconds: float = 0.0
    tools_used: List[str] = field(default_factory=list)
    model_calls: int = 0
    stop_reason: str = "done"


@dataclass
class OrchestratorRun:
    """Result and trace of one orchestrated run."""

    question: str
    answer: str
    stop_reason: str
    plan: Plan
    steps: List[OrchestratorStep] = field(default_factory=list)
    passages: List[Dict[str, Any]] = field(default_factory=list)
    elapsed_seconds: float = 0.0

    @property
    def tools_used(self) -> List[str]:
        """``search_documents`` per search step, then the tools each model called."""
        used: List[str] = []
        for step in self.steps:
            used += ["search_documents"] if step.kind == "search" else step.tools_used
        return used

    @property
    def model_calls(self) -> int:
        """Model calls over all steps, the planner included."""
        return sum(step.model_calls for step in self.steps)

    @property
    def models_used(self) -> List[str]:
        """Distinct models, in the order they were first used."""
        return list(dict.fromkeys(step.model for step in self.steps if step.model))

    def to_dict(self) -> Dict[str, Any]:
        """JSON-serializable trace."""
        return {"question": self.question, "answer": self.answer,
                "stop_reason": self.stop_reason, "plan": self.plan.to_dict(),
                "models_used": self.models_used, "tools_used": self.tools_used,
                "elapsed_seconds": round(self.elapsed_seconds, 3),
                "retrieved": [p.get("document_id") for p in self.passages],
                "steps": [dict(step.__dict__, seconds=round(step.seconds, 2))
                          for step in self.steps]}


class Orchestrator:  # pylint: disable=too-few-public-methods,too-many-instance-attributes
    """Plan, then search / calculate / answer step by step; see the module docstring."""

    def __init__(self, model_for: ModelFor, rag, *, top_k: int = 3,  # pylint: disable=too-many-arguments
                 min_score: Optional[float] = None, max_seconds: float = 300.0,
                 max_steps: int = MAX_STEPS, rag_template: str = RAG_SYSTEM,
                 agent_mode: str = "auto",
                 loop_repeats: Optional[int] = LOOP_REPEATS) -> None:
        self.model_for = model_for
        self.rag = rag
        self.top_k = top_k
        self.min_score = min_score
        self.max_seconds = max_seconds
        self.max_steps = max_steps
        self.rag_template = rag_template
        self.agent_mode = agent_mode
        self.loop_repeats = loop_repeats
        self._deadline = 0.0

    def _remaining(self) -> float:
        return self._deadline - time.perf_counter()

    def _chat(self, llm, messages) -> Tuple[str, str]:
        """(text, stop reason) of one guarded model call."""
        try:
            result = guarded_chat(llm, messages, max_seconds=max(self._remaining(), 0.1),
                                  loop_repeats=self.loop_repeats)
        except LLMError as exc:
            return "", f"llm_error: {type(exc).__name__}: {exc}"
        finish = result.finish_reason or "stop"
        return result.text or "", finish if finish in ("time_limit", "loop") else "done"

    def _plan(self, question: str, run: OrchestratorRun) -> Plan:
        name, llm = self.model_for("tools", question)
        step = OrchestratorStep("plan", question, model=name, model_calls=1)
        start = time.perf_counter()
        text, step.stop_reason = self._chat(llm, [
            {"role": "system", "content": planner_prompt(self.max_steps)},
            {"role": "user", "content": question}])
        step.output, step.seconds = text, time.perf_counter() - start
        run.steps.append(step)
        return parse_plan(text, question, self.max_steps)

    def _search(self, plan_step: PlanStep, run: OrchestratorRun) -> OrchestratorStep:
        step = OrchestratorStep("search", plan_step.input)
        start = time.perf_counter()
        used, _ = split_by_score(self.rag.retrieve(plan_step.input, self.top_k), self.min_score)
        known = {p.get("document_id") for p in run.passages}
        run.passages += [p for p in used if p.get("document_id") not in known]
        step.output = ", ".join(str(p.get("document_id")) for p in used) or "(nothing found)"
        step.seconds = time.perf_counter() - start
        return step

    def _context(self, run: OrchestratorRun, notes: List[str]) -> str:
        system = rag_system_prompt(run.passages, self.rag_template)
        return system + (NOTES_HEADER + "\n".join(notes) if notes else "")

    def _calculate(self, plan_step: PlanStep, question: str, run: OrchestratorRun,
                   notes: List[str]) -> OrchestratorStep:
        name, llm = self.model_for("tools", question)
        step = OrchestratorStep("calculate", plan_step.input, model=name)
        agent = ToolAgent(llm, ToolRegistry([CALCULATOR]), mode=self.agent_mode, max_steps=3,
                          max_seconds=max(self._remaining(), 0.1),
                          system_prompt=self._context(run, notes) + "\n\n" + CALCULATE_SYSTEM,
                          loop_repeats=self.loop_repeats)
        result = agent.run(f"Question: {question}\nCompute: {plan_step.input or question}")
        step.output = result.answer or ""
        step.seconds = result.elapsed_seconds
        step.tools_used = result.tools_used
        step.model_calls = len(result.steps)
        step.stop_reason = "done" if result.stop_reason == "answered" else result.stop_reason
        return step

    def _answer(self, question: str, run: OrchestratorRun, notes: List[str]) -> OrchestratorStep:
        name, llm = self.model_for("documents" if run.passages else "chat", question)
        step = OrchestratorStep("answer", question, model=name, model_calls=1)
        start = time.perf_counter()
        step.output, step.stop_reason = self._chat(llm, [
            {"role": "system", "content": self._context(run, notes)},
            {"role": "user", "content": question}])
        step.seconds = time.perf_counter() - start
        return step

    def run(self, question: str) -> OrchestratorRun:
        """Plan and execute; see the module docstring."""
        start = time.perf_counter()
        self._deadline = start + self.max_seconds
        run = OrchestratorRun(question, "", "answered", Plan([]))
        run.plan = self._plan(question, run)
        notes: List[str] = []
        for plan_step in run.plan.steps:
            if run.steps[-1].stop_reason.startswith("llm_error"):
                run.stop_reason = run.steps[-1].stop_reason  # the server failed: stop
                break
            if self._remaining() <= 0:
                run.stop_reason = "time_limit"
                break
            if plan_step.kind == "search":
                run.steps.append(self._search(plan_step, run))
            elif plan_step.kind == "calculate":
                step = self._calculate(plan_step, question, run, notes)
                run.steps.append(step)
                if step.output:
                    notes.append(f"- {plan_step.input or 'result'}: {step.output.strip()}")
            else:
                step = self._answer(question, run, notes)
                run.steps.append(step)
                run.answer = step.output.strip()
                if step.stop_reason != "done":
                    run.stop_reason = step.stop_reason
        if not run.answer and notes and run.stop_reason == "time_limit":
            run.answer = notes[-1]  # out of time before the answer: the last result
        if not run.answer and run.stop_reason == "answered":
            run.stop_reason = "no_answer"
        run.elapsed_seconds = time.perf_counter() - start
        return run
