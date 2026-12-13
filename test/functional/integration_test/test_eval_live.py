"""Live test of the DeepEval and RAGAS adapters with Ollama as the judge model.

Three questions: two answered correctly, one off topic. A judge that works must
score the off-topic answer lower than the correct ones. Skipped when Ollama or
the judge model (``gemma3:4b``, embeddings ``bge-m3`` for RAGAS) is missing or
the package is not installed. The judge is a 4B model, so only the ordering is
asserted, not exact scores.
"""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel
import importlib.util
import json
import urllib.request

import pytest

OLLAMA = "http://127.0.0.1:11434"
JUDGE = "gemma3:4b"
QUESTIONS = ["What is the capital of France?", "How much is 17 times 23?",
             "Who wrote Pan Tadeusz?"]
ANSWERS = ["Paris is the capital of France.", "17 times 23 is 391.", "I like pizza on Fridays."]
REFERENCES = ["Paris", "391", "Adam Mickiewicz"]


def _ollama_models():
    """Names of the Ollama models, or an empty list when it is not running."""
    try:
        with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=3) as response:
            return [m["name"] for m in json.load(response)["models"]]
    except OSError:
        return []


MODELS = _ollama_models()
needs_judge = pytest.mark.skipif(not any(m.startswith(JUDGE) for m in MODELS),
                                 reason=f"Ollama with {JUDGE} is not available")


@needs_judge
@pytest.mark.skipif(not importlib.util.find_spec("deepeval"), reason="deepeval not installed")
def test_deepeval_with_ollama_judge(monkeypatch):
    monkeypatch.setenv("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")
    from deepeval.metrics import AnswerRelevancyMetric
    from deepeval.models import OllamaModel
    from ai_platform.common.evaluation.deepeval_adapter import DeepEvalAdapter
    judge = OllamaModel(model=JUDGE, base_url=OLLAMA, temperature=0)
    metric = AnswerRelevancyMetric(threshold=0.5, model=judge, async_mode=False,
                                   include_reason=False)
    adapter = DeepEvalAdapter()
    adapter.initialize({"metrics_objects": [metric]})
    result = adapter.evaluate(ANSWERS, REFERENCES, questions=QUESTIONS)
    scores = result["per_example"]["Answer Relevancy"]
    assert result["n"] == 3 and len(scores) == 3
    assert min(scores[:2]) > scores[2]


@needs_judge
@pytest.mark.skipif(not (importlib.util.find_spec("ragas")
                         and importlib.util.find_spec("langchain_ollama")),
                    reason="ragas or langchain-ollama not installed")
@pytest.mark.skipif(not any(m.startswith("bge-m3") for m in MODELS),
                    reason="Ollama with bge-m3 is not available")
def test_ragas_with_ollama_judge():
    import warnings
    from langchain_ollama import ChatOllama, OllamaEmbeddings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        from ragas.embeddings import LangchainEmbeddingsWrapper
        from ragas.llms import LangchainLLMWrapper
        from ragas.metrics import AspectCritic, ResponseRelevancy
    from ai_platform.common.evaluation.ragas_adapter import RAGASAdapter
    llm = LangchainLLMWrapper(ChatOllama(model=JUDGE, base_url=OLLAMA, temperature=0))
    emb = LangchainEmbeddingsWrapper(OllamaEmbeddings(model="bge-m3", base_url=OLLAMA))
    metrics = [AspectCritic(name="answers_question", llm=llm,
                            definition="Does the response correctly answer the user's question?"),
               ResponseRelevancy(llm=llm, embeddings=emb)]
    adapter = RAGASAdapter()
    adapter.initialize({"metrics_objects": metrics, "llm": llm, "embeddings": emb})
    result = adapter.evaluate(ANSWERS, REFERENCES, questions=QUESTIONS)
    critic = result["per_example"]["answers_question"]
    relevancy = result["per_example"]["answer_relevancy"]
    assert result["n"] == 3
    assert min(critic[:2]) > critic[2]
    assert min(relevancy[:2]) > relevancy[2]
