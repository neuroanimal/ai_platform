# pylint: disable=invalid-name,line-too-long,import-error,no-name-in-module,missing-function-docstring,import-outside-toplevel
"""Tests that need packages of the independent venv ``~/repo/.venv.ai-free``.

AutoGluon, CrewAI and langchain-openai conflict with the Back-End constraints of
``.venv.ai313``, so these tests skip there (``importorskip``) and run with
``/home/estagrz/repo/.venv.ai-free/bin/python -m pytest``. The CrewAI and
langchain-openai tests also need Ollama with ``qwen2.5:0.5b``.
"""
import importlib.util
import os
import warnings

import numpy as np
import pytest

from ai_platform.common.framework.tool_probe import CASES, INSTRUCTIONS, ToolProbe, run_case
from ai_platform.common.llm.ollama_adapter import OllamaAdapter

warnings.filterwarnings("ignore")

URL = os.environ.get("AI_PLATFORM_OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("AI_PLATFORM_OLLAMA_MODEL", "qwen2.5:0.5b")
QUESTION = "What is 2+3? Answer with the number only."
TOOL_MODELS = os.environ.get("AI_PLATFORM_TOOL_MODELS",
                             "llama3.1:8b,qwen3:4b-instruct,qwen2.5:3b").split(",")


def need_ollama(model: str = MODEL) -> None:
    """Skip unless Ollama is reachable and serves ``model`` (default MODEL)."""
    probe = OllamaAdapter()
    probe.initialize({"base_url": URL, "model": model})
    health = probe.health()
    if not health["reachable"]:
        pytest.skip(f"Ollama not running at {URL}")
    if model not in health["models"]:
        pytest.skip(f"model {model!r} not installed in Ollama")


def test_automl_autogluon_backend():
    pytest.importorskip("autogluon.tabular")
    from ai_platform.backend.service_layer.ai_algorithms.automl.automl import AutoML, available_backends
    assert "autogluon" in available_backends()
    X = np.random.default_rng(0).standard_normal((200, 4))
    y = (X[:, 0] + X[:, 1] > 0).astype(int)
    with AutoML("autogluon") as automl:
        result = automl.fit(X, y, "classification", time_budget_s=20)
        assert result.backend == "autogluon" and result.leaderboard
        assert result.leaderboard[0].score > 0.8
        assert len(automl.predict(X[:5])) == 5


def test_automl_pycaret_and_autosklearn_absent_from_ai313():
    """Where the library is missing the backend is not offered and says what to install."""
    from ai_platform.backend.service_layer.ai_algorithms.automl.automl import AutoML, available_backends
    for name, module in (("pycaret", "pycaret"), ("autosklearn", "autosklearn")):
        if importlib.util.find_spec(module):
            pytest.skip(f"{module} installed: not verified here, run the backend by hand")
        assert name not in available_backends()
        with pytest.raises(ImportError):
            AutoML(name).fit(np.zeros((4, 2)), np.array([0, 1, 0, 1]))


def test_crewai_crew_against_ollama():
    pytest.importorskip("crewai")
    need_ollama()
    from crewai import LLM, Agent, Crew, Task
    from ai_platform.common.framework.crewai_adapter import CrewAIAdapter
    llm = LLM(model=f"ollama/{MODEL}", base_url=URL, temperature=0)
    agent = Agent(role="Calculator", goal="Answer arithmetic questions with a number only",
                  backstory="A terse calculator.", llm=llm, allow_delegation=False)
    task = Task(description="{q}", expected_output="A single number", agent=agent)
    crew = Crew(agents=[agent], tasks=[task])
    adapter = CrewAIAdapter()
    adapter.initialize({"crew": crew})
    result = adapter.execute({"input": {"q": QUESTION}})
    assert "5" in str(result["output"])


def test_langchain_openai_chat_against_ollama():
    pytest.importorskip("langchain_openai")
    need_ollama()
    from ai_platform.common.framework.langchain_adapter import LangChainAdapter
    adapter = LangChainAdapter()
    adapter.initialize({"prompt": "{q}", "chat_openai": {"base_url": f"{URL}/v1", "model": MODEL}})
    assert "5" in adapter.execute({"input": QUESTION})["output"]


def check_tool_calling(framework: str, model: str, probe: ToolProbe, ask) -> None:
    """Run both tool cases through ``ask``; the tool must be called and the answer right."""
    for case in CASES:
        row = run_case(probe, ask, framework, model, case)
        assert row["tool_called"], f"{framework}/{model}: {row['tool']} tool was not called ({row})"
        assert row["correct"], f"{framework}/{model}: wrong answer after the tool call ({row})"


@pytest.mark.parametrize("model", TOOL_MODELS)
def test_tool_calling_langchain_openai(model):
    """langchain-openai ``ChatOpenAI`` against Ollama ``/v1`` inside a ``create_agent`` agent."""
    pytest.importorskip("langchain_openai")
    need_ollama(model)
    from langchain.agents import create_agent
    from langchain_core.tools import StructuredTool
    from langchain_openai import ChatOpenAI
    from ai_platform.common.framework.langchain_adapter import LangChainAdapter
    probe = ToolProbe()
    tools = [StructuredTool.from_function(probe.calculator, name="calculator"),
             StructuredTool.from_function(probe.lookup, name="lookup")]
    agent = create_agent(ChatOpenAI(base_url=f"{URL}/v1", model=model, api_key="x", temperature=0),
                         tools, system_prompt=INSTRUCTIONS)
    adapter = LangChainAdapter()
    adapter.initialize({"runnable": agent})

    def ask(question):
        result = adapter.execute({"input": {"messages": [("user", question)]}})
        return str(result["output"]["messages"][-1].content)
    check_tool_calling("LangChain-openai", model, probe, ask)


@pytest.mark.parametrize("model", TOOL_MODELS)
def test_tool_calling_crewai(model):
    """A CrewAI agent with two ``@tool`` functions, through CrewAIAdapter."""
    pytest.importorskip("crewai")
    need_ollama(model)
    from crewai import LLM, Agent, Crew, Task
    from crewai.tools import tool
    from ai_platform.common.framework.crewai_adapter import CrewAIAdapter
    probe = ToolProbe()

    @tool("calculator")
    def calculator(expression: str) -> str:
        """Evaluate an arithmetic expression such as 1234 * 5678."""
        return probe.calculator(expression)

    @tool("lookup")
    def lookup(name: str) -> str:
        """Look up the access code of a project by its name, for example Zephyr."""
        return probe.lookup(name)

    llm = LLM(model=f"ollama/{model}", base_url=URL, temperature=0)

    def ask(question):
        agent = Agent(role="Assistant", goal="Answer using the tools", backstory=INSTRUCTIONS,
                      llm=llm, tools=[calculator, lookup], allow_delegation=False)
        task = Task(description="{q}", expected_output="The answer only", agent=agent)
        adapter = CrewAIAdapter()
        adapter.initialize({"crew": Crew(agents=[agent], tasks=[task])})
        return str(adapter.execute({"input": {"q": question}})["output"])
    check_tool_calling("CrewAI", model, probe, ask)
