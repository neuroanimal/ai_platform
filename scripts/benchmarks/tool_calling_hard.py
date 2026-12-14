"""Harder tool-calling benchmark: framework x model x case against a local Ollama.

    python scripts/benchmarks/tool_calling_hard.py --models qwen2.5:3b --frameworks LangChain
    python scripts/benchmarks/tool_calling_hard.py --report-only

Cases are in ``ai_platform.common.framework.tool_probe_hard``. Every run is appended to
``AI_PLATFORM_HARD_TOOL_LOG`` (JSON lines); ``--report-only`` builds the HTML and Markdown
tables from that file, under ``doc/report/benchmarks/<date>/``.
"""

# pylint: disable=import-outside-toplevel,import-error,too-many-locals
import argparse
import html
import json
import os
import signal
import time
import warnings
from collections import defaultdict
from pathlib import Path

from ai_platform.common.framework import tool_probe_hard as hard

warnings.filterwarnings("ignore")
URL = os.environ.get("AI_PLATFORM_OLLAMA_URL", "http://127.0.0.1:11434")
MODELS = ["llama3.1:8b", "qwen3:4b-instruct", "qwen2.5:3b", "llama3.2:3b", "qwen2.5:1.5b"]
CASE_TIMEOUT = 180


def build_langchain(model, tools):
    """LangChain ``create_agent`` with ChatOllama."""
    from langchain.agents import create_agent
    from langchain_core.tools import StructuredTool
    from langchain_ollama import ChatOllama
    agent = create_agent(ChatOllama(model=model, base_url=URL, temperature=0),
                         [StructuredTool.from_function(f, name=n) for n, f in tools.items()],
                         system_prompt=hard.INSTRUCTIONS)
    return lambda q: str(agent.invoke({"messages": [("user", q)]})["messages"][-1].content)


def build_langgraph(model, tools):
    """LangGraph prebuilt ReAct agent with ChatOllama."""
    from langchain_core.tools import StructuredTool
    from langchain_ollama import ChatOllama
    from langgraph.prebuilt import create_react_agent
    graph = create_react_agent(ChatOllama(model=model, base_url=URL, temperature=0),
                               [StructuredTool.from_function(f, name=n) for n, f in tools.items()],
                               prompt=hard.INSTRUCTIONS)
    return lambda q: str(graph.invoke({"messages": [("user", q)]})["messages"][-1].content)


def build_openai_agents(model, tools):
    """OpenAI Agents SDK over Ollama ``/v1``."""
    import agents
    import openai
    client = openai.AsyncOpenAI(base_url=URL + "/v1", api_key="x")
    agent = agents.Agent(name="a", instructions=hard.INSTRUCTIONS,
                         tools=[agents.function_tool(f) for f in tools.values()],
                         model=agents.OpenAIChatCompletionsModel(model=model, openai_client=client),
                         model_settings=agents.ModelSettings(temperature=0))
    return lambda q: str(agents.Runner.run_sync(agent, q, max_turns=6).final_output)


def build_pydantic_ai(model, tools):
    """PydanticAI over Ollama ``/v1``."""
    import pydantic_ai
    from pydantic_ai.models.openai import OpenAIChatModel
    from pydantic_ai.providers.openai import OpenAIProvider
    chat = OpenAIChatModel(model, provider=OpenAIProvider(base_url=URL + "/v1", api_key="x"))
    agent = pydantic_ai.Agent(chat, instructions=hard.INSTRUCTIONS, tools=list(tools.values()),
                              model_settings={"temperature": 0})
    return lambda q: str(agent.run_sync(q).output)


def build_google_adk(model, tools):
    """Google ADK through LiteLLM (``ollama_chat/``); a fresh session per question."""
    import asyncio
    from google.adk.agents import LlmAgent
    from google.adk.models.lite_llm import LiteLlm
    from google.adk.runners import InMemoryRunner
    from google.genai import types
    agent = LlmAgent(name="assistant", instruction=hard.INSTRUCTIONS, tools=list(tools.values()),
                     model=LiteLlm(model=f"ollama_chat/{model}", api_base=URL))

    async def ask_once(question):
        runner = InMemoryRunner(agent=agent, app_name="hard")
        session = await runner.session_service.create_session(app_name="hard", user_id="u")
        text = ""
        message = types.Content(role="user", parts=[types.Part(text=question)])
        async for event in runner.run_async(user_id="u", session_id=session.id,
                                            new_message=message):
            if event.is_final_response() and event.content and event.content.parts:
                text = "".join(p.text or "" for p in event.content.parts)
        return text
    return lambda q: asyncio.run(ask_once(q))


BUILDERS = {"LangChain": build_langchain, "LangGraph": build_langgraph,
            "OpenAIAgents": build_openai_agents, "PydanticAI": build_pydantic_ai,
            "GoogleADK": build_google_adk}


def _timeout(_signum, _frame):
    """SIGALRM handler: abort a case that hangs."""
    raise TimeoutError(f"case took more than {CASE_TIMEOUT} s")


def run(models, frameworks):
    """Run every framework x model x case and append the rows to the result log."""
    signal.signal(signal.SIGALRM, _timeout)
    for model in models:
        for framework in frameworks:
            probe = hard.HardProbe()
            try:
                ask = BUILDERS[framework](model, probe.make_tools())
            except Exception as err:  # pylint: disable=broad-exception-caught
                print(framework, model, "build failed", err)
                continue
            for case in hard.CASES:
                signal.alarm(CASE_TIMEOUT)
                row = hard.run_hard_case(probe, ask, framework, model, case)
                signal.alarm(0)
                print(framework, model, case, row["right_tool"], row["correct"],
                      row["seconds"], row["error"], flush=True)


def load_rows(path):
    """Read the JSON-lines log; a later row replaces an earlier one with the same key."""
    rows = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        rows[(row["framework"], row["model"], row["case"])] = row
    return list(rows.values())


def cell(row):
    """One table cell: tool / answer / seconds."""
    def mark(ok):
        """yes or no."""
        return "yes" if ok else "no"
    return f"{mark(row['right_tool'])} / {mark(row['correct'])} / {row['seconds']}s"


def report(rows, out_dir):
    """Write ``tool_calling_hard.md`` and ``.html`` and return their paths."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cases = list(hard.CASES)
    models = [m for m in MODELS if any(r["model"] == m for r in rows)]
    frameworks = [f for f in BUILDERS if any(r["framework"] == f for r in rows)]
    by_key = {(r["framework"], r["model"], r["case"]): r for r in rows}
    score = defaultdict(lambda: [0, 0, 0.0])
    for r in rows:
        s = score[r["model"]]
        s[0] += r["right_tool"]
        s[1] += r["correct"]
        s[2] += r["seconds"]
    total = defaultdict(int)
    for r in rows:
        total[r["model"]] += 1
    head = ["Framework", "Model"] + cases
    table = [[f, m] + [cell(by_key[(f, m, c)]) if (f, m, c) in by_key else "-" for c in cases]
             for f in frameworks for m in models]
    ranking = sorted(models, key=lambda m: (-score[m][1], -score[m][0], score[m][2]))
    summary = [[m, f"{score[m][0]}/{total[m]}", f"{score[m][1]}/{total[m]}",
                f"{score[m][2] / max(total[m], 1):.1f}"] for m in ranking]
    sh = ["Model", "Right tool", "Correct answer", "Mean seconds"]
    md = ["# Tool calling, harder cases (framework x model x case)", "",
          "Each cell: called the right tools and no decoy / correct answer / seconds. "
          "Ollama only, temperature 0, call log asserted. Cases: " + ", ".join(cases) + ".", "",
          "## Per model", "", "| " + " | ".join(sh) + " |", "|" + "---|" * len(sh)]
    md += ["| " + " | ".join(r) + " |" for r in summary]
    md += ["", "## Per framework", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    md += ["| " + " | ".join(r) + " |" for r in table]
    errors = [r for r in rows if r["error"]]
    if errors:
        md += ["", "## Errors", ""] + [f"- {r['framework']} / {r['model']} / {r['case']}: "
                                        f"{r['error']}" for r in errors]
    (out_dir / "tool_calling_hard.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    def tbl(header, body):
        """An HTML table."""
        cells = "".join(f"<th>{html.escape(h)}</th>" for h in header)
        lines = [f"<table><thead><tr>{cells}</tr></thead><tbody>"]
        for line in body:
            lines.append("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in line) + "</tr>")
        return "\n".join(lines) + "</tbody></table>"
    page = ("<!doctype html><html lang='en'><meta charset='utf-8'><title>Tool calling, harder "
            "cases</title><style>body{font-family:sans-serif}table{border-collapse:collapse}"
            "td,th{border:1px solid #888;padding:4px 8px;text-align:left}</style><body>"
            "<h1>Tool calling, harder cases</h1><p>Cell: right tools and no decoy / correct "
            "answer / seconds. Ollama only, temperature 0.</p><h2>Per model</h2>"
            + tbl(sh, summary) + "<h2>Per framework</h2>" + tbl(head, table) + "</body></html>")
    (out_dir / "tool_calling_hard.html").write_text(page, encoding="utf-8")
    return out_dir / "tool_calling_hard.md", out_dir / "tool_calling_hard.html"


def main():
    """Parse arguments, run, build the report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", default=",".join(MODELS))
    parser.add_argument("--frameworks", default=",".join(BUILDERS))
    parser.add_argument("--report-only", action="store_true")
    parser.add_argument("--out-dir", default=None)
    args = parser.parse_args()
    if not args.report_only:
        run(args.models.split(","), args.frameworks.split(","))
    out = Path(args.out_dir or Path(__file__).resolve().parents[2] / "doc/report/benchmarks"
               / time.strftime("%Y-%m-%d"))
    print(*report(load_rows(hard.RESULT_LOG), out), sep="\n")


if __name__ == "__main__":
    main()
