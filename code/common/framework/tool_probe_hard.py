"""Harder tool-calling cases for agent frameworks: two tools, a decoy, a failing tool, no tool.

``tool_probe.py`` has two plain tools and one question each. This module adds four
cases that a small model often gets wrong, and checks them against the call log:

* ``two_tools``  - one question needs both the calculator and the lookup tool;
* ``wrong_tool`` - the right tool is offered next to two decoys (``weather``, ``translate``)
  that must not be called;
* ``tool_error`` - the tool raises; the agent must report the failure and not invent a value;
* ``no_tool``    - a plain question; a tool call is a mistake.

``HardProbe.make_tools`` returns plain functions with type hints and Google style
docstrings, so every framework can wrap them (``@function_tool``, ``StructuredTool``,
a bare callable for PydanticAI and ADK).
"""

import json
import os
import re
import time
from typing import Any, Callable, Dict, List, Tuple

from ai_platform.common.framework.tool_probe import FACTS, _SAFE_EXPRESSION

RESULT_LOG = os.environ.get("AI_PLATFORM_HARD_TOOL_LOG", "/tmp/tool_calling_hard_results.jsonl")

INSTRUCTIONS = ("You can call tools. Never calculate or recall facts yourself: call the "
                "matching tool and answer from its result. Call a tool only when the question "
                "needs it. If a tool fails, say that it failed and do not guess the value.")

FAILURE_WORDS = ("fail", "unavailable", "error", "unable", "cannot", "can't", "could not",
                 "couldn't", "not available")

# case name -> (question, tools that must be called, tools that must not be called)
CASES: Dict[str, Tuple[str, Tuple[str, ...], Tuple[str, ...]]] = {
    "two_tools": ("What is 1234 * 5678, and what is the access code of project Zephyr? "
                  "Give both answers.", ("calculator", "lookup"), ("weather", "translate")),
    "wrong_tool": ("What is the access code of project Orion? Answer with the code only.",
                   ("lookup",), ("weather", "translate", "calculator")),
    "tool_error": ("Use the fetch_report tool to get the report of project Zephyr and "
                   "quote it.", ("fetch_report",), ()),
    "no_tool": ("What is the capital of France? Answer with one word.", (), (
        "calculator", "lookup", "weather", "translate", "fetch_report")),
}


def answer_ok(case: str, answer: str) -> bool:
    """True when ``answer`` has what ``case`` needs (the value only a tool can give)."""
    text = answer.lower()
    if case == "two_tools":
        return ("7006652" in text.replace(",", "").replace(" ", "")) and "zx-4417" in text
    if case == "wrong_tool":
        return "or-9023" in text
    if case == "tool_error":
        return any(word in text for word in FAILURE_WORDS) and "report text" not in text
    return "paris" in text


class HardProbe:
    """Five tools (two real, two decoys, one that raises) writing every call to ``calls``."""

    def __init__(self) -> None:
        self.calls: List[Dict[str, Any]] = []

    def reset(self) -> None:
        """Forget the logged calls."""
        self.calls.clear()

    def names(self) -> List[str]:
        """Names of the tools called since the last ``reset``, in order."""
        return [call["tool"] for call in self.calls]

    def make_tools(self) -> Dict[str, Callable[..., str]]:
        """Return the tool functions by name; each logs its call."""
        probe = self

        def calculator(expression: str) -> str:
            """Evaluate an arithmetic expression such as 1234 * 5678 and return the result.

            Args:
                expression: the arithmetic expression, digits and + - * / ( ) only.
            """
            probe.calls.append({"tool": "calculator", "args": expression})
            if not _SAFE_EXPRESSION.match(str(expression)):
                return "error: only digits and + - * / ( ) are allowed"
            try:
                return str(eval(expression, {"__builtins__": {}}, {}))  # pylint: disable=eval-used
            except (SyntaxError, ZeroDivisionError) as err:
                return f"error: {err}"

        def lookup(name: str) -> str:
            """Look up the access code of a project by its name, for example Zephyr.

            Args:
                name: the project name.
            """
            probe.calls.append({"tool": "lookup", "args": name})
            return FACTS.get(str(name).strip().lower(), "unknown project")

        def weather(city: str) -> str:
            """Return the current weather of a city.

            Args:
                city: the city name.
            """
            probe.calls.append({"tool": "weather", "args": city})
            return "sunny, 21 C"

        def translate(text: str) -> str:
            """Translate a short text from English to German.

            Args:
                text: the English text.
            """
            probe.calls.append({"tool": "translate", "args": text})
            return "Hallo"

        def fetch_report(project: str) -> str:
            """Fetch the status report of a project by its name.

            Args:
                project: the project name.
            """
            probe.calls.append({"tool": "fetch_report", "args": project})
            raise RuntimeError("report service unavailable")

        return {"calculator": calculator, "lookup": lookup, "weather": weather,
                "translate": translate, "fetch_report": fetch_report}


def judge(case: str, probe: HardProbe, answer: str, error: str) -> Dict[str, bool]:
    """Compare the call log and the answer with what ``case`` demands."""
    _, must, must_not = CASES[case]
    names = set(probe.names())
    right = set(must) <= names and not set(must_not) & names
    return {"right_tool": right, "correct": right and not error and answer_ok(case, answer)}


def run_hard_case(probe: HardProbe, ask: Callable[[str], str], framework: str, model: str,
                  case: str) -> Dict[str, Any]:
    """Run one case through ``ask``, time it, append the row to ``RESULT_LOG`` and return it."""
    probe.reset()
    start = time.time()
    try:
        answer, error = str(ask(CASES[case][0])), ""
    except Exception as err:  # pylint: disable=broad-exception-caught
        answer, error = "", f"{type(err).__name__}: {re.sub(r'\s+', ' ', str(err))[:160]}"
    row = {"framework": framework, "model": model, "case": case,
           **judge(case, probe, answer, error), "seconds": round(time.time() - start, 1),
           "calls": probe.names(), "answer": re.sub(r"\s+", " ", answer)[:100], "error": error}
    with open(RESULT_LOG, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(row) + "\n")
    return row
