"""Probe for tool-calling agents: two plain tools, a call log and a result log.

Every agent framework wants its own tool wrapper (``@tool``, ``@function_tool``,
a plain function, ...), but the function underneath can be the same. ``ToolProbe``
holds a calculator and a lookup function that write each call to ``calls``, so a
test can assert that the agent really called the tool instead of answering from
memory, and ``record`` appends one line per run to a JSON-lines file so the
framework x model table can be built afterwards.

The facts are made up on purpose (a model cannot know the access code of project
Zephyr), and the multiplication is large enough that a small model gets it wrong
without the tool.
"""

import json
import os
import re
import time
from typing import Any, Callable, Dict, List

RESULT_LOG = os.environ.get("AI_PLATFORM_TOOL_LOG", "/tmp/tool_calling_results.jsonl")

FACTS = {"zephyr": "ZX-4417", "orion": "OR-9023"}

CASES = (
    ("calculator", "Use the calculator tool to compute 1234 * 5678. Answer with the number only.",
     "7006652"),
    ("lookup", "Use the lookup tool to find the access code of project Zephyr. "
               "Answer with the code only.", "ZX-4417"),
)

INSTRUCTIONS = ("You have the tools `calculator` and `lookup`. Never calculate or recall facts "
                "yourself: call the matching tool, then answer from its result.")

_SAFE_EXPRESSION = re.compile(r"^[0-9+\-*/(). ]+$")


class ToolProbe:
    """A calculator and a lookup function that log every call."""

    def __init__(self) -> None:
        self.calls: List[Dict[str, Any]] = []

    def calculator(self, expression: str) -> str:
        """Evaluate an arithmetic expression such as ``1234 * 5678`` and return the result."""
        self.calls.append({"tool": "calculator", "args": expression})
        if not _SAFE_EXPRESSION.match(str(expression)):
            return "error: only digits and + - * / ( ) are allowed"
        try:
            return str(eval(expression, {"__builtins__": {}}, {}))  # pylint: disable=eval-used
        except (SyntaxError, ZeroDivisionError) as err:
            return f"error: {err}"

    def lookup(self, name: str) -> str:
        """Look up the access code of a project by its name, for example ``Zephyr``."""
        self.calls.append({"tool": "lookup", "args": name})
        return FACTS.get(str(name).strip().lower(), "unknown project")

    def called(self, tool: str) -> bool:
        """True when ``tool`` was called at least once since the last ``reset``."""
        return any(call["tool"] == tool for call in self.calls)

    def reset(self) -> None:
        """Forget the logged calls."""
        self.calls.clear()


def run_case(probe: ToolProbe, ask: Callable[[str], str], framework: str, model: str,
             case: tuple) -> Dict[str, Any]:
    """Run one question through ``ask``, time it, log the result and return it."""
    tool, question, expected = case
    probe.reset()
    start = time.time()
    try:
        answer, error = str(ask(question)), ""
    except Exception as err:  # pylint: disable=broad-exception-caught
        answer, error = "", f"{type(err).__name__}: {str(err)[:200]}"
    row = {"framework": framework, "model": model, "tool": tool,
           "tool_called": probe.called(tool), "correct": expected.lower() in answer.lower(),
           "seconds": round(time.time() - start, 1), "answer": answer[:80], "error": error}
    with open(RESULT_LOG, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(row) + "\n")
    return row
