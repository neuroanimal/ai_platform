# Evaluation Tool Support

Model and LLM evaluation tool adapters.

## Supported Tools

- **RAGAS**: RAG evaluation framework
- **HuggingFace Evaluate**: Metrics library
- **MLflow**: Experiment tracking
- **Weights & Biases**: ML experiment tracking
- **TensorBoard**: Visualization toolkit
- **DeepEval**: LLM evaluation framework
- **LangSmith**: LangChain evaluation
- **Trulens**: LLM observability
- **HumanLoop**: Human feedback and evaluation

## Usage

```python
from code.common.evaluation.evaluation_registry import get_registry
from code.common.evaluation.ragas_adapter import RAGASAdapter

registry = get_registry()
registry.register("ragas", RAGASAdapter)

evaluator = registry.get("ragas")
evaluator.initialize({})
results = evaluator.evaluate(predictions, references)
print(results)
evaluator.shutdown()
```

## Observability and drift adapters

- `langfuse_adapter.py` - native metrics exported to Langfuse (>= 3 SDK) as one trace with a span per
  example and one numeric score per metric. Unit-tested with a fake client; not run against a server.
- `evidently_adapter.py` - data drift between two DataFrames (`evaluate(current, reference, html_path=...)`),
  Evidently >= 0.7, writes the HTML report.
- DeepEval and RAGAS were run live with Ollama (`gemma3:4b`, `bge-m3`): `test/functional/integration_test/test_eval_live.py`.
