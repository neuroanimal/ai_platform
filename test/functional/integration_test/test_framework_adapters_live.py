# pylint: disable=import-error,no-name-in-module,missing-function-docstring,import-outside-toplevel
"""Live tests of the agent framework adapters against a local Ollama.

Each test builds a minimal agent/graph with the real framework and runs one
task through the platform adapter. A test is skipped when its framework is not
installed or Ollama / the model is missing.

    AI_PLATFORM_OLLAMA_URL    default http://127.0.0.1:11434
    AI_PLATFORM_OLLAMA_MODEL  default qwen2.5:0.5b

Not covered here: CrewAI and langchain-openai (their pins conflict with the
Back-End constraints of ``.venv.ai313``; LangChain is driven through
``langchain-ollama`` instead). They run in ``test_free_venv_live.py``.

Tool-calling tests (``test_tool_calling_*``): the agent gets a calculator and a
lookup tool (``common/framework/tool_probe.py``) and must really call them; the
test asserts on the tool's call log, and the answer is checked against the value
only the tool can give. They run once per model in ``TOOL_MODELS`` (override with
``AI_PLATFORM_TOOL_MODELS``, comma separated) and append a line per run to
``AI_PLATFORM_TOOL_LOG`` (default ``/tmp/tool_calling_results.jsonl``).
"""

import importlib.util
import os
import warnings

import pytest

from ai_platform.common.framework.framework_support import FrameworkError
from ai_platform.common.framework.tool_probe import CASES, INSTRUCTIONS, ToolProbe, run_case
from ai_platform.common.llm.ollama_adapter import OllamaAdapter

warnings.filterwarnings("ignore")

URL = os.environ.get("AI_PLATFORM_OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("AI_PLATFORM_OLLAMA_MODEL", "qwen2.5:0.5b")
QUESTION = "What is 2+3? Answer with the number only."
TOOL_MODELS = os.environ.get("AI_PLATFORM_TOOL_MODELS",
                             "llama3.1:8b,qwen3:4b-instruct,qwen2.5:3b").split(",")


def need(*modules):
    """Skip unless every module is importable and Ollama serves MODEL."""
    for name in modules:
        if not importlib.util.find_spec(name.split(".")[0]):
            pytest.skip(f"{name} not installed")
    probe = OllamaAdapter()
    probe.initialize({"base_url": URL, "model": MODEL})
    health = probe.health()
    if not health["reachable"]:
        pytest.skip(f"Ollama not running at {URL}")
    if MODEL not in health["models"]:
        pytest.skip(f"model {MODEL!r} not installed in Ollama")
    return probe


def test_langchain_runnable_chatollama():
    need("langchain_core", "langchain_ollama")
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_ollama import ChatOllama
    from ai_platform.common.framework.langchain_adapter import LangChainAdapter
    chain = (ChatPromptTemplate.from_messages([("human", "{q}")])
             | ChatOllama(model=MODEL, base_url=URL, temperature=0) | StrOutputParser())
    adapter = LangChainAdapter()
    adapter.initialize({"runnable": chain})
    result = adapter.execute({"input": {"q": QUESTION}})
    assert "5" in result["output"]


def test_langchain_prompt_with_platform_llm():
    llm = need("langchain_core")
    from ai_platform.common.framework.langchain_adapter import LangChainAdapter
    adapter = LangChainAdapter()
    adapter.initialize({"prompt": "{q}", "llm": llm})
    assert "5" in adapter.execute({"input": QUESTION})["output"]


def test_langgraph_compiled_graph_chatollama():
    need("langgraph", "langchain_ollama")
    from langchain_ollama import ChatOllama
    from langgraph.graph import END, START, StateGraph
    from ai_platform.common.framework.langgraph_adapter import LangGraphAdapter
    chat = ChatOllama(model=MODEL, base_url=URL, temperature=0)

    def node(state):
        return {"output": chat.invoke(state["input"]).content}

    builder = StateGraph(dict)
    builder.add_node("llm", node)
    builder.add_edge(START, "llm")
    builder.add_edge("llm", END)
    adapter = LangGraphAdapter()
    adapter.initialize({"graph": builder.compile()})
    assert "5" in adapter.execute({"input": QUESTION})["output"]


def test_langgraph_built_from_platform_llm():
    llm = need("langgraph")
    from ai_platform.common.framework.langgraph_adapter import LangGraphAdapter
    adapter = LangGraphAdapter()
    adapter.initialize({"llm": llm})
    assert "5" in adapter.execute({"input": QUESTION})["output"]


def test_openai_agents_adapter_built_from_url():
    need("agents")
    from ai_platform.common.framework.openai_agents_adapter import OpenAIAgentsAdapter
    adapter = OpenAIAgentsAdapter()
    adapter.initialize({"base_url": URL, "model": MODEL, "temperature": 0})
    result = adapter.execute({"input": QUESTION})
    assert "5" in result["output"]
    assert result["framework"] == "OpenAIAgents"


def test_openai_agents_adapter_given_agent():
    need("agents")
    import agents
    import openai
    from ai_platform.common.framework.openai_agents_adapter import OpenAIAgentsAdapter
    client = openai.AsyncOpenAI(base_url=URL + "/v1", api_key="x")
    agent = agents.Agent(name="a", instructions="Answer briefly.",
                         model=agents.OpenAIChatCompletionsModel(model=MODEL, openai_client=client))
    adapter = OpenAIAgentsAdapter()
    adapter.initialize({"agent": agent})
    assert "5" in adapter.execute({"input": QUESTION})["output"]


def test_google_adk_adapter_built_from_litellm():
    need("google.adk", "litellm")
    from ai_platform.common.framework.google_adk_adapter import GoogleADKAdapter
    adapter = GoogleADKAdapter()
    adapter.initialize({"model": f"ollama_chat/{MODEL}", "api_base": URL})
    result = adapter.execute({"input": QUESTION})
    assert "5" in result["output"]
    assert result["raw"]


def test_adapters_need_configuration():
    from ai_platform.common.framework.google_adk_adapter import GoogleADKAdapter
    from ai_platform.common.framework.openai_agents_adapter import OpenAIAgentsAdapter
    if importlib.util.find_spec("agents"):
        with pytest.raises(FrameworkError):
            OpenAIAgentsAdapter().initialize({})
    if importlib.util.find_spec("google.adk"):
        with pytest.raises(FrameworkError):
            GoogleADKAdapter().initialize({})


# --- tool-calling agents -------------------------------------------------------------------


def need_tool_model(model, *modules):
    """Skip unless the modules are importable and Ollama serves ``model``."""
    for name in modules:
        if not importlib.util.find_spec(name.split(".")[0]):
            pytest.skip(f"{name} not installed")
    probe = OllamaAdapter()
    probe.initialize({"base_url": URL, "model": model})
    health = probe.health()
    if not health["reachable"]:
        pytest.skip(f"Ollama not running at {URL}")
    if model not in health["models"]:
        pytest.skip(f"model {model!r} not installed in Ollama")


def last_message_text(output):
    """The text of the last message of a LangChain / LangGraph final state."""
    return str(output["messages"][-1].content)


def check_tool_calling(framework, model, ask):
    """Run both cases through ``ask`` and assert the tool was called and the answer is right."""
    probe = ask.probe
    rows = [run_case(probe, ask, framework, model, case) for case in CASES]
    for row in rows:
        assert row["tool_called"], f"{framework}/{model}: {row['tool']} tool was not called ({row})"
        assert row["correct"], f"{framework}/{model}: wrong answer after the tool call ({row})"


class Ask:
    """A callable ``question -> text`` that carries the ToolProbe its tools write to."""

    def __init__(self, probe, function):
        self.probe = probe
        self.function = function

    def __call__(self, question):
        return self.function(question)


@pytest.mark.parametrize("model", TOOL_MODELS)
def test_tool_calling_langchain(model):
    need_tool_model(model, "langchain", "langchain_ollama")
    from langchain.agents import create_agent
    from langchain_core.tools import StructuredTool
    from langchain_ollama import ChatOllama
    from ai_platform.common.framework.langchain_adapter import LangChainAdapter
    probe = ToolProbe()
    tools = [StructuredTool.from_function(probe.calculator, name="calculator"),
             StructuredTool.from_function(probe.lookup, name="lookup")]
    agent = create_agent(ChatOllama(model=model, base_url=URL, temperature=0), tools,
                         system_prompt=INSTRUCTIONS)
    adapter = LangChainAdapter()
    adapter.initialize({"runnable": agent})

    def ask(question):
        result = adapter.execute({"input": {"messages": [("user", question)]}})
        return last_message_text(result["output"])
    check_tool_calling("LangChain", model, Ask(probe, ask))


@pytest.mark.parametrize("model", TOOL_MODELS)
def test_tool_calling_langgraph(model):
    need_tool_model(model, "langgraph", "langchain_ollama")
    from langchain_core.tools import StructuredTool
    from langchain_ollama import ChatOllama
    from langgraph.prebuilt import create_react_agent
    from ai_platform.common.framework.langgraph_adapter import LangGraphAdapter
    probe = ToolProbe()
    tools = [StructuredTool.from_function(probe.calculator, name="calculator"),
             StructuredTool.from_function(probe.lookup, name="lookup")]
    graph = create_react_agent(ChatOllama(model=model, base_url=URL, temperature=0), tools,
                               prompt=INSTRUCTIONS)
    adapter = LangGraphAdapter()
    adapter.initialize({"graph": graph})

    def ask(question):
        result = adapter.execute({"input": {"messages": [("user", question)]}})
        return last_message_text(result["output"])
    check_tool_calling("LangGraph", model, Ask(probe, ask))


@pytest.mark.parametrize("model", TOOL_MODELS)
def test_tool_calling_openai_agents(model):
    need_tool_model(model, "agents")
    import agents
    import openai
    from ai_platform.common.framework.openai_agents_adapter import OpenAIAgentsAdapter
    probe = ToolProbe()

    def calculator(expression: str) -> str:
        """Evaluate an arithmetic expression such as 1234 * 5678."""
        return probe.calculator(expression)

    def lookup(name: str) -> str:
        """Look up the access code of a project by its name."""
        return probe.lookup(name)

    client = openai.AsyncOpenAI(base_url=URL + "/v1", api_key="x")
    agent = agents.Agent(name="a", instructions=INSTRUCTIONS,
                         tools=[agents.function_tool(calculator), agents.function_tool(lookup)],
                         model=agents.OpenAIChatCompletionsModel(model=model, openai_client=client),
                         model_settings=agents.ModelSettings(temperature=0))
    adapter = OpenAIAgentsAdapter()
    adapter.initialize({"agent": agent})
    check_tool_calling("OpenAIAgents", model,
                       Ask(probe, lambda q: adapter.execute({"input": q, "max_turns": 6})["output"]))


@pytest.mark.parametrize("model", TOOL_MODELS)
def test_tool_calling_google_adk(model):
    need_tool_model(model, "google.adk", "litellm")
    from google.adk.agents import LlmAgent
    from google.adk.models.lite_llm import LiteLlm
    from ai_platform.common.framework.google_adk_adapter import GoogleADKAdapter
    probe = ToolProbe()

    def calculator(expression: str) -> str:
        """Evaluate an arithmetic expression such as 1234 * 5678.

        Args:
            expression: the arithmetic expression.
        """
        return probe.calculator(expression)

    def lookup(name: str) -> str:
        """Look up the access code of a project by its name.

        Args:
            name: the project name.
        """
        return probe.lookup(name)

    agent = LlmAgent(name="assistant", instruction=INSTRUCTIONS, tools=[calculator, lookup],
                     model=LiteLlm(model=f"ollama_chat/{model}", api_base=URL))
    adapter = GoogleADKAdapter()
    adapter.initialize({"agent": agent})
    check_tool_calling("GoogleADK", model,
                       Ask(probe, lambda q: adapter.execute({"input": q})["output"]))


@pytest.mark.parametrize("model", TOOL_MODELS)
def test_tool_calling_pydantic_ai(model):
    need_tool_model(model, "pydantic_ai")
    import pydantic_ai
    from pydantic_ai.models.openai import OpenAIChatModel
    from pydantic_ai.providers.openai import OpenAIProvider
    from ai_platform.common.framework.pydantic_ai_adapter import PydanticAIAdapter
    probe = ToolProbe()

    def calculator(expression: str) -> str:
        """Evaluate an arithmetic expression such as 1234 * 5678."""
        return probe.calculator(expression)

    def lookup(name: str) -> str:
        """Look up the access code of a project by its name."""
        return probe.lookup(name)

    chat = OpenAIChatModel(model, provider=OpenAIProvider(base_url=URL + "/v1", api_key="x"))
    agent = pydantic_ai.Agent(chat, instructions=INSTRUCTIONS, tools=[calculator, lookup],
                              model_settings={"temperature": 0})
    adapter = PydanticAIAdapter()
    adapter.initialize({"agent": agent})
    check_tool_calling("PydanticAI", model,
                       Ask(probe, lambda q: adapter.execute({"input": q})["output"]))


# ---- adapters verified on 2026-12-14 (task 36_unverified_adapters) against qwen2.5:3b
VERIFY_MODEL = os.environ.get("AI_PLATFORM_VERIFY_MODEL", "qwen2.5:3b")
PONG = "Reply with the single word: pong"


def need_verify_model(*modules):
    """Skip unless the modules import and Ollama serves VERIFY_MODEL."""
    for name in modules:
        if not importlib.util.find_spec(name.split(".")[0]):
            pytest.skip(f"{name} not installed")
    probe = OllamaAdapter()
    probe.initialize({"base_url": URL, "model": VERIFY_MODEL})
    health = probe.health()
    if not health["reachable"]:
        pytest.skip(f"Ollama not running at {URL}")
    if VERIFY_MODEL not in health["models"]:
        pytest.skip(f"model {VERIFY_MODEL!r} not installed in Ollama")


def test_haystack_pipeline_against_ollama():
    need_verify_model("haystack")
    from haystack import Pipeline
    from haystack.components.builders import ChatPromptBuilder
    from haystack.components.generators.chat import OpenAIChatGenerator
    from haystack.dataclasses import ChatMessage
    from haystack.utils import Secret
    from ai_platform.common.framework.haystack_adapter import HaystackAdapter
    generator = OpenAIChatGenerator(model=VERIFY_MODEL, api_key=Secret.from_token("x"),
                                    api_base_url=URL + "/v1",
                                    generation_kwargs={"max_tokens": 20, "temperature": 0})
    pipeline = Pipeline()
    pipeline.add_component("b", ChatPromptBuilder(template=[ChatMessage.from_user("{{q}}")],
                                                  required_variables=["q"]))
    pipeline.add_component("g", generator)
    pipeline.connect("b.prompt", "g.messages")
    adapter = HaystackAdapter()
    adapter.initialize({"pipeline": pipeline})
    result = adapter.execute({"input": {"b": {"q": PONG}}})
    assert "pong" in result["output"]["g"]["replies"][0].text.lower()


def test_griptape_agent_against_ollama():
    need_verify_model("griptape")
    from griptape.drivers.prompt.openai import OpenAiChatPromptDriver
    from griptape.structures import Agent
    from ai_platform.common.framework.griptape_adapter import GriptapeAdapter
    agent = Agent(prompt_driver=OpenAiChatPromptDriver(
        model=VERIFY_MODEL, base_url=URL + "/v1", api_key="x", max_tokens=20, temperature=0),
        tools=[])
    adapter = GriptapeAdapter()
    adapter.initialize({"structure": agent})
    assert "pong" in adapter.execute({"input": PONG})["output"].lower()


def test_outlines_generator_against_ollama():
    need_verify_model("outlines", "ollama")
    import json
    import ollama
    import outlines
    from pydantic import BaseModel
    from ai_platform.common.framework.outlines_adapter import OutlinesAdapter

    class Answer(BaseModel):
        city: str

    model = outlines.from_ollama(ollama.Client(host=URL), VERIFY_MODEL)
    adapter = OutlinesAdapter()
    adapter.initialize({"generator": outlines.Generator(model, Answer)})
    result = adapter.execute({"input": "Capital of France? Answer as JSON.",
                              "kwargs": {"options": {"temperature": 0, "num_predict": 40}}})
    # Outlines 1.x returns the constrained output as a JSON string, not a parsed object
    assert json.loads(result["output"])["city"] == "Paris"
