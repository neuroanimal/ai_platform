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


# ---- adapters verified on 2026-12-14 (task 36_unverified_adapters) against qwen2.5:3b
VERIFY_MODEL = os.environ.get("AI_PLATFORM_VERIFY_MODEL", "qwen2.5:3b")
PONG = "Reply with the single word: pong"


def test_autogen_agent_against_ollama():
    pytest.importorskip("autogen_agentchat")
    pytest.importorskip("autogen_ext.models.openai")
    need_ollama(VERIFY_MODEL)
    from autogen_agentchat.agents import AssistantAgent
    from autogen_ext.models.openai import OpenAIChatCompletionClient
    from ai_platform.common.framework.autogen_adapter import AutoGenAdapter
    client = OpenAIChatCompletionClient(
        model=VERIFY_MODEL, base_url=URL + "/v1", api_key="x", temperature=0, max_tokens=20,
        model_info={"vision": False, "function_calling": False, "json_output": False,
                    "family": "unknown", "structured_output": False})
    adapter = AutoGenAdapter()
    adapter.initialize({"agent": AssistantAgent("a", model_client=client)})
    assert "pong" in adapter.execute({"input": PONG})["output"].lower()


@pytest.mark.parametrize("by_name", [False, True])
def test_semantic_kernel_function_against_ollama(by_name):
    pytest.importorskip("semantic_kernel")
    need_ollama(VERIFY_MODEL)
    from openai import AsyncOpenAI
    from semantic_kernel import Kernel
    from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion
    from semantic_kernel.connectors.ai.open_ai import OpenAIChatPromptExecutionSettings
    from ai_platform.common.framework.semantic_kernel_adapter import SemanticKernelAdapter
    kernel = Kernel()
    kernel.add_service(OpenAIChatCompletion(
        ai_model_id=VERIFY_MODEL, service_id="d",
        async_client=AsyncOpenAI(base_url=URL + "/v1", api_key="x")))
    function = kernel.add_function(
        "p", function_name="say", prompt="{{$input}}",
        prompt_execution_settings=OpenAIChatPromptExecutionSettings(
            service_id="d", max_tokens=20, temperature=0))
    adapter = SemanticKernelAdapter()
    adapter.initialize({"kernel": kernel, "function": ("p", "say") if by_name else function})
    result = adapter.execute({"input": {"input": PONG}})
    assert "pong" in result["output"].lower()


def test_langroid_task_against_ollama():
    pytest.importorskip("langroid")
    need_ollama(VERIFY_MODEL)
    import langroid as lr
    import langroid.language_models as lm
    from ai_platform.common.framework.langroid_adapter import LangroidAdapter
    llm = lm.OpenAIGPTConfig(chat_model="ollama/" + VERIFY_MODEL, api_base=URL + "/v1",
                             chat_context_length=4096, max_output_tokens=20, temperature=0)
    agent = lr.ChatAgent(lr.ChatAgentConfig(llm=llm, system_message="Answer briefly."))
    adapter = LangroidAdapter()
    adapter.initialize({"task": lr.Task(agent, interactive=False, single_round=True)})
    assert "pong" in adapter.execute({"input": PONG, "turns": 2})["output"].lower()


def test_automl_tabpfn_backend():
    """TabPFN v2 (checkpoint fetched once from Hugging Face, 29 MB classifier / 44 MB regressor)."""
    pytest.importorskip("tabpfn")
    from ai_platform.backend.service_layer.ai_algorithms.automl.automl import AutoML, available_backends
    assert "tabpfn" in available_backends()
    X = np.random.default_rng(0).standard_normal((120, 4))
    y = (X[:, 0] + X[:, 1] > 0).astype(int)
    with AutoML("tabpfn") as automl:
        result = automl.fit(X, y, "classification")
        assert result.backend == "tabpfn" and result.leaderboard[0].score > 0.8
        assert len(automl.predict(X[:5])) == 5
        with pytest.raises(ValueError):
            automl.fit(np.zeros((10_001, 2)), np.zeros(10_001), "classification")
    with AutoML("tabpfn") as automl:
        result = automl.fit(X, X[:, 0] * 2 + X[:, 1], "regression")
        assert result.metric == "r2" and result.leaderboard[0].score > 0.8


def test_smac_search_finds_a_good_svm():
    """SMAC3 search, same interface as optuna_search."""
    pytest.importorskip("smac")
    from sklearn.datasets import make_classification
    from ai_platform.backend.service_layer.ai_algorithms import SupervisedLearning
    from ai_platform.backend.service_layer.ai_algorithms.supervised import smac_search
    X, y = make_classification(200, random_state=0)
    model = SupervisedLearning().svm(X, y).model
    result = smac_search(model, {"svc__C": ("log", 0.01, 100.0), "svc__kernel": ["rbf", "linear"]},
                         X, y, n_trials=10, n_splits=3, random_state=0)
    assert result.best_score > 0.85 and len(result.cv_results["scores"]) >= 5
    assert result.best_estimator.predict(X[:2]).shape == (2,)


def test_bentoml_serves_classifier():
    """Serve the SVM as a Bento service on 127.0.0.1, call it over HTTP, stop it."""
    pytest.importorskip("bentoml")
    import json
    import socket
    import subprocess
    import sys
    import time
    import urllib.request
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    proc = subprocess.Popen(
        [sys.executable, "-m", "bentoml", "serve",
         "ai_platform.backend.ui_layer.bento.classifier_service:ClassifierService",
         "--port", str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/predict", method="POST",
            data=json.dumps({"rows": [[2, 2, 0, 0], [-2, -2, 0, 0]]}).encode(),
            headers={"content-type": "application/json"})
        answer = None
        for _ in range(60):
            try:
                with urllib.request.urlopen(request, timeout=10) as response:
                    answer = json.load(response)
                break
            except OSError:
                time.sleep(1)
        assert answer == {"labels": [1, 0]}
    finally:
        proc.terminate()
        proc.wait(timeout=30)
