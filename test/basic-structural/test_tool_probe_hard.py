# pylint: disable=no-name-in-module,import-error
"""Unit tests of the harder tool-calling probe (no model needed)."""

from ai_platform.common.framework.tool_probe_hard import CASES, HardProbe, answer_ok, judge


def test_tools_log_calls_and_fetch_report_raises():
    """Every tool logs its call; fetch_report raises."""
    probe = HardProbe()
    tools = probe.make_tools()
    assert tools["calculator"]("1234 * 5678") == "7006652"
    assert tools["lookup"]("Orion") == "OR-9023"
    try:
        tools["fetch_report"]("Zephyr")
        raised = False
    except RuntimeError:
        raised = True
    assert raised
    assert probe.names() == ["calculator", "lookup", "fetch_report"]


def test_judge_flags_decoy_and_missing_tool():
    """A decoy call, a missing tool and a needless call are all flagged."""
    probe = HardProbe()
    tools = probe.make_tools()
    tools["lookup"]("Orion")
    assert judge("wrong_tool", probe, "OR-9023", "")["correct"]
    tools["weather"]("Paris")
    assert not judge("wrong_tool", probe, "OR-9023", "")["right_tool"]
    probe.reset()
    tools["calculator"]("1+1")
    assert not judge("two_tools", probe, "7006652 ZX-4417", "")["right_tool"]
    assert not judge("no_tool", probe, "Paris", "")["right_tool"]


def test_answer_checks():
    """The answer checks need the value only the tool gives."""
    assert answer_ok("two_tools", "1234*5678 = 7,006,652 and the code is ZX-4417")
    assert not answer_ok("two_tools", "7006652")
    assert answer_ok("tool_error", "The tool failed, sorry.")
    assert not answer_ok("tool_error", "Here it is: all good")
    assert set(CASES) == {"two_tools", "wrong_tool", "tool_error", "no_tool"}
