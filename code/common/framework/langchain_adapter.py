"""LangChain adapter (``langchain-core`` Runnables).

Configuration, one of:

- ``runnable``: any LangChain ``Runnable`` (chain, agent executor, ...);
  ``execute({"input": x})`` calls ``runnable.invoke(x)``;
- ``prompt`` (template string, f-string syntax) and ``llm`` (a platform LLM
  adapter): the adapter builds ``PromptTemplate | <llm call> | StrOutputParser``
  for you. ``input`` is then a dict of template variables (or a string for a
  template with one variable).

- ``prompt`` and ``chat_openai`` (dict: ``base_url``, ``model``, optional ``api_key``,
  ``temperature``): the adapter builds ``PromptTemplate | ChatOpenAI |
  StrOutputParser`` with ``langchain-openai``, which talks to any OpenAI-compatible
  server (Ollama at ``http://127.0.0.1:11434/v1``, LocalAI, vLLM, OpenAI).
  ``langchain-openai`` is not in ``.venv.ai313`` (Back-End constraints) but is in
  ``.venv.ai-free``, where ``test_framework_adapters_free_live.py`` runs it.

``output`` is the chain's result (a string for the built chain).
Verified against langchain-core 1.2.19 on 2026-12-13: a
``ChatPromptTemplate | ChatOllama | StrOutputParser`` chain (``langchain-ollama``
1.0.1) and the built ``prompt`` + ``llm`` chain, both against Ollama
(``test_framework_adapters_live.py``). ``langchain-openai`` could not be
installed next to the Back-End constraints of ``.venv.ai313``.
Previously a stub echoing the task; the class name and the
FrameworkAdapter methods are unchanged.
"""

from typing import Any, Dict

from ai_platform.common.framework.framework_support import (
    FrameworkBase,
    FrameworkError,
    require_module,
    task_input,
)


class LangChainAdapter(FrameworkBase):
    """Runs a LangChain Runnable."""

    FRAMEWORK = "LangChain"

    def __init__(self):
        super().__init__()
        self.runnable = None

    def _setup(self, config: Dict[str, Any]) -> None:
        if config.get("runnable") is not None:
            self.runnable = config["runnable"]
            return
        if config.get("chat_openai") and config.get("prompt"):
            prompts = require_module("langchain_core.prompts", "langchain-core")
            parsers = require_module("langchain_core.output_parsers", "langchain-core")
            openai_module = require_module("langchain_openai", "langchain-openai")
            cfg = config["chat_openai"]
            chat = openai_module.ChatOpenAI(
                base_url=cfg["base_url"], model=cfg["model"],
                api_key=cfg.get("api_key", "not-needed"),
                temperature=cfg.get("temperature", 0))
            self.runnable = (prompts.PromptTemplate.from_template(config["prompt"])
                             | chat | parsers.StrOutputParser())
            return
        if not config.get("prompt") or config.get("llm") is None:
            raise FrameworkError("LangChainAdapter needs 'runnable', or 'prompt' and 'llm'")
        prompts = require_module("langchain_core.prompts", "langchain-core")
        runnables = require_module("langchain_core.runnables", "langchain-core")
        parsers = require_module("langchain_core.output_parsers", "langchain-core")
        llm = config["llm"]

        def call_llm(prompt_value) -> str:
            return llm.chat_completion([{"role": "user", "content": prompt_value.to_string()}]).text

        self.runnable = (prompts.PromptTemplate.from_template(config["prompt"])
                         | runnables.RunnableLambda(call_llm)
                         | parsers.StrOutputParser())

    def _run(self, task: Dict[str, Any]):
        value = task_input(task)
        if isinstance(value, str) and self.config.get("prompt"):
            variables = self.runnable.first.input_variables
            if len(variables) != 1:
                raise FrameworkError(f"input must be a dict of {variables}")
            value = {variables[0]: value}
        result = self.runnable.invoke(value)
        return result, result
