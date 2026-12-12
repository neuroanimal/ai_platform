"""
Plans of the agent orchestrator: what a planner model may ask for, and how
its reply becomes a plan that can be executed.

A plan is a short list of steps, each of one kind:

- ``search``: look up ``input`` in the documents (done by code, not a model);
- ``calculate``: compute ``input`` from what is known so far (a model with
  the calculator tool);
- ``answer``: write the final answer (a model, with the passages found and
  the intermediate results) - always the last step, exactly once.

``parse_plan`` accepts the planner's reply as it comes - JSON in a code
fence, prose around it, a bare list - and never fails: an unusable reply
becomes ``fallback_plan`` (search the question, then answer), with
``source = "fallback"`` and the reason, so a report can count how often
the planner was not followed. Steps after the answer are dropped, a missing
answer is appended, and the number of steps is capped; every such repair is
listed in ``Plan.repairs``.

A step of an unknown or missing kind is not merely dropped: the planner
meant something there, and executing the rest would skip it (2026-11-30:
bielik-4.5b q8 wrote ``"kinda"`` for ``"kind"`` and the plan lost its
search). Such a plan becomes the fallback plan, with the reason. The same
holds for a step that is not a JSON object at all (e.g. a bare string): it
used to be dropped with a repair note, which skipped it just the same.

Pure functions only (no model calls), so this sits in the domain layer.
"""

import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

STEP_KINDS = ("search", "calculate", "answer")
MAX_STEPS = 5

PLANNER_PROMPT = """You plan how to answer a question. Tools available to the steps:
- search: looks up a short query in the company documents (facts about firms are ONLY there);
- calculate: computes something exactly from the facts found so far (arithmetic);
- answer: writes the final answer.
Reply with ONLY one JSON object, no other text:
{{"steps": [{{"kind": "search", "input": "<query>"}}, {{"kind": "calculate", "input": "<what to compute>"}}, {{"kind": "answer"}}]}}
Rules: at most {max_steps} steps; the last step is "answer"; use "search" for any fact about a
company, person or place in the documents; use "calculate" only when arithmetic is needed;
for general knowledge plan only [{{"kind": "answer"}}]. Write search queries in the language
of the question."""


@dataclass(frozen=True)
class PlanStep:
    """One step: its kind and its input (a query, or what to compute)."""

    kind: str
    input: str = ""


@dataclass
class Plan:
    """Executable plan with where it came from and what was repaired."""

    steps: List[PlanStep]
    source: str = "planner"           # "planner" or "fallback"
    repairs: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """JSON-serializable form."""
        return {"steps": [{"kind": s.kind, "input": s.input} for s in self.steps],
                "source": self.source, "repairs": list(self.repairs)}


def planner_prompt(max_steps: int = MAX_STEPS) -> str:
    """System prompt for the planner model."""
    return PLANNER_PROMPT.format(max_steps=max_steps)


def fallback_plan(question: str, reason: str) -> Plan:
    """Search the question, then answer - the plan used when the planner's is unusable."""
    return Plan([PlanStep("search", question), PlanStep("answer")], source="fallback",
                repairs=[reason])


def _first_json(text: str) -> Optional[Any]:
    """The first JSON object or list in ``text`` (code fences and prose allowed)."""
    decoder = json.JSONDecoder()
    for match in re.finditer(r"[\[{]", text):
        try:
            value, _ = decoder.raw_decode(text[match.start():])
        except ValueError:
            continue
        if isinstance(value, (dict, list)):
            return value
    return None


def _raw_steps(value: Any) -> Tuple[Optional[List[Any]], str]:
    if isinstance(value, list):
        return value, ""
    if isinstance(value, dict):
        for key in ("steps", "plan"):
            if isinstance(value.get(key), list):
                return value[key], ""
        if "kind" in value:
            return [value], "a single step instead of a list"
    return None, "no list of steps"


def parse_plan(text: str, question: str, max_steps: int = MAX_STEPS) -> Plan:
    """The planner's reply as an executable plan; see the module docstring."""
    value = _first_json(text or "")
    if value is None:
        return fallback_plan(question, "planner reply is not JSON")
    raw, note = _raw_steps(value)
    if raw is None:
        return fallback_plan(question, f"planner reply has {note}")
    repairs = [note] if note else []
    steps: List[PlanStep] = []
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            return fallback_plan(question,
                                 f"planner wrote a step that is not an object: {item!r:.40}")
        kind = str(item.get("kind") or item.get("type") or item.get("tool") or "").lower()
        if kind not in STEP_KINDS:
            return fallback_plan(question, f"planner wrote a step of unknown kind {kind!r}")
        argument = item.get("input", item.get("query", item.get("expression", "")))
        argument = "" if argument is None else str(argument).strip()
        if kind == "search" and not argument:
            argument = question
            repairs.append("empty search query replaced by the question")
        steps.append(PlanStep(kind, argument))
        if kind == "answer":
            if index < len(raw) - 1:
                repairs.append("dropped steps after the answer")
            break
    if not steps or steps[-1].kind != "answer":
        steps.append(PlanStep("answer"))
        repairs.append("appended the missing answer step")
    if len(steps) > max_steps:
        steps = steps[:max_steps - 1] + [steps[-1]]
        repairs.append(f"capped at {max_steps} steps")
    return Plan(steps, "planner", repairs)
