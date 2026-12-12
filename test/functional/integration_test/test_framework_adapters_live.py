# pylint: disable=import-error,no-name-in-module,missing-function-docstring,import-outside-toplevel
"""Live tests of the agent framework adapters against a local Ollama.

Each test builds a minimal agent/graph with the real framework and runs one
task through the platform adapter. A test is skipped when its framework is not
installed or Ollama / the model is missing.

    AI_PLATFORM_OLLAMA_URL    default http://127.0.0.1:11434
    AI_PLATFORM_OLLAMA_MODEL  default qwen2.5:0.5b

Not covered: CrewAI and langchain-openai (their pins conflict with the
Back-End constraints of ``.venv.ai313``; LangChain is driven through
``langchain-ollama`` instead).
"""

import importlib.util
import os
import warnings

import pytest

from ai_platform.common.framework.framework_support import FrameworkError
from ai_platform.common.llm.ollama_adapter import OllamaAdapter

warnings.filterwarnings("ignore")

URL = os.environ.get("AI_PLATFORM_OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("AI_PLATFORM_OLLAMA_MODEL", "qwen2.5:0.5b")
QUESTION = "What is 2+3? Answer with the number only."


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
