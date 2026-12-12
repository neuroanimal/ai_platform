"""Orchestrator v0: plan parsing (domain) and step execution (service)."""

import json

from ai_platform.backend.domain_layer.business_logic.agent_orchestration.plan import (
    PlanStep,
    parse_plan,
    planner_prompt,
)
from ai_platform.backend.service_layer.macro.agent_orchestration.orchestrator import (
    Orchestrator,
    single_model,
)
from ai_platform.common.llm.chat_result import ChatResult, StreamChunk, ToolCall

Q = "Ile kosztuje 12 przeglądów po 49 zł w firmie Nordwind?"


def test_plan_from_fenced_json_with_prose():
    text = ('Plan:\n```json\n{"steps": [{"kind": "search", "input": "cena przeglądu"}, '
            '{"kind": "calculate", "input": "12 * 49"}, {"kind": "answer"}]}\n```')
    plan = parse_plan(text, Q)
    assert plan.source == "planner" and not plan.repairs
    assert plan.steps == [PlanStep("search", "cena przeglądu"), PlanStep("calculate", "12 * 49"),
                          PlanStep("answer")]


def test_plan_repairs_are_listed():
    plan = parse_plan(json.dumps([{"type": "search", "query": ""},
                                  {"kind": "answer"}, {"kind": "search", "input": "x"}]), Q)
    assert [s.kind for s in plan.steps] == ["search", "answer"]
    assert plan.steps[0].input == Q
    assert len(plan.repairs) == 2  # empty query, steps after the answer


def test_unknown_step_kind_falls_back():
    plan = parse_plan(json.dumps({"steps": [{"kinda": "search"}, {"kind": "answer"}]}), Q)
    assert plan.source == "fallback" and "unknown kind" in plan.repairs[0]


def test_step_that_is_not_an_object_falls_back():
    plan = parse_plan(json.dumps({"steps": ["search cena przeglądu", {"kind": "answer"}]}), Q)
    assert plan.source == "fallback" and "not an object" in plan.repairs[0]
    assert [s.kind for s in plan.steps] == ["search", "answer"]


def test_plan_appends_answer_and_caps():
    steps = [{"kind": "search", "input": str(n)} for n in range(9)]
    plan = parse_plan(json.dumps({"steps": steps}), Q, max_steps=4)
    assert len(plan.steps) == 4 and plan.steps[-1].kind == "answer"
    assert any("capped" in r for r in plan.repairs)


def test_unusable_reply_falls_back():
    plan = parse_plan("Najpierw poszukam w dokumentach.", Q)
    assert plan.source == "fallback"
    assert [s.kind for s in plan.steps] == ["search", "answer"]
    assert "{" not in planner_prompt(3).split("{\"steps\"")[0]  # format() left no braces


class ScriptedLLM:
    """Streams or returns scripted replies in order; records the messages."""

    def __init__(self, replies, model="m"):
        self.replies = list(replies)
        self.model = model
        self.seen = []

    def stream_chat(self, messages, **_):
        """Next reply as one streamed chunk."""
        self.seen.append(messages)
        yield StreamChunk(self.replies.pop(0), "stop")

    def chat_completion(self, messages, **_):
        """Next reply (a ChatResult as is, text wrapped)."""
        self.seen.append(messages)
        reply = self.replies.pop(0)
        return reply if isinstance(reply, ChatResult) else ChatResult(text=reply, model="m")


class FakeRAG:
    """Two documents; returns the one whose words occur in the query."""

    DOCS = {"nordwind_service": "Przegląd ciężarówki w Nordwind kosztuje 49 zł.",
            "nordwind_fleet": "Nordwind ma 19 ciężarówek elektrycznych."}

    def __init__(self):
        self.queries = []

    def retrieve(self, query, top_k):
        """Score 0.9 for a matching document, 0.1 otherwise."""
        self.queries.append(query)
        hits = [{"document_id": d, "text": t,
                 "score": 0.9 if any(w in t.lower() for w in query.lower().split()) else 0.1}
                for d, t in self.DOCS.items()]
        return sorted(hits, key=lambda h: -h["score"])[:top_k]


def calc_call(expression):
    """Native tool call of the calculator."""
    args = {"expression": expression}
    return ChatResult(text="", model="m", finish_reason="tool_calls",
                      tool_calls=[ToolCall("c1", "calculator", args, json.dumps(args))])


def test_orchestrator_runs_search_calculate_answer():
    plan = json.dumps({"steps": [{"kind": "search", "input": "przegląd"},
                                 {"kind": "calculate", "input": "12 * 49"},
                                 {"kind": "answer"}]})
    llm = ScriptedLLM([plan, calc_call("12 * 49"), "588", "Koszt to 588 zł."])
    rag = FakeRAG()
    run = Orchestrator(single_model("m", llm), rag, min_score=0.5, agent_mode="native").run(Q)
    assert run.stop_reason == "answered" and run.answer == "Koszt to 588 zł."
    assert [s.kind for s in run.steps] == ["plan", "search", "calculate", "answer"]
    assert run.tools_used == ["search_documents", "calculator"]
    assert [p["document_id"] for p in run.passages] == ["nordwind_service"]  # floor applied
    final_system = llm.seen[-1][0]["content"]
    assert "49 zł" in final_system and "588" in final_system  # passage and note reach it
    assert run.model_calls == 1 + 2 + 1
    assert run.to_dict()["plan"]["source"] == "planner"


def test_orchestrator_routes_each_kind():
    routed = []
    models = {"tools": ScriptedLLM([json.dumps([{"kind": "search", "input": "ciężarówek"},
                                                {"kind": "answer"}])]),
              "documents": ScriptedLLM(["19"])}

    def model_for(kind, text):
        routed.append(kind)
        return f"model-{kind}", models[kind]

    run = Orchestrator(model_for, FakeRAG(), min_score=0.5).run("Ile ciężarówek ma Nordwind?")
    assert routed == ["tools", "documents"] and run.answer == "19"
    assert run.models_used == ["model-tools", "model-documents"]


def test_orchestrator_general_question_and_fallback():
    general = ScriptedLLM(['{"steps": [{"kind": "answer"}]}', "Warszawa"])
    run = Orchestrator(single_model("m", general), FakeRAG()).run("Stolica Polski?")
    assert [s.kind for s in run.steps] == ["plan", "answer"] and run.answer == "Warszawa"

    prose = ScriptedLLM(["Poszukam.", "19"])
    rag = FakeRAG()
    run = Orchestrator(single_model("m", prose), rag, min_score=0.5).run("ciężarówek Nordwind?")
    assert run.plan.source == "fallback" and rag.queries == ["ciężarówek Nordwind?"]


def test_orchestrator_stops_at_the_time_limit():
    llm = ScriptedLLM(['{"steps": [{"kind": "search", "input": "x"}, {"kind": "answer"}]}'])
    run = Orchestrator(single_model("m", llm), FakeRAG(), max_seconds=0.0).run(Q)
    assert run.stop_reason == "time_limit" and run.answer == ""
