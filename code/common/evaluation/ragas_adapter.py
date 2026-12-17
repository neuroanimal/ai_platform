"""RAGAS adapter (https://docs.ragas.io), ragas >= 0.2 API.

Builds an ``EvaluationDataset`` from single-turn samples and runs
``ragas.evaluate``. Most RAGAS metrics are LLM-judged, so an LLM (and for
some metrics embeddings) must be supplied in RAGAS's own wrapper types.

Configuration:

    metrics_objects   list of RAGAS metric instances (required), e.g.
                      [Faithfulness(), ResponseRelevancy()]
    llm, embeddings   RAGAS-wrapped models passed to ``ragas.evaluate``

``evaluate(predictions, references, questions=[...], contexts=[[...], ...])``
maps to the sample fields ``response``, ``reference``, ``user_input`` and
``retrieved_contexts``.

Metrics from ``ragas.metrics.collections`` (RAGAS >= 0.4, e.g. ``Faithfulness(llm=...)``;
the old ``ragas.metrics`` imports are deprecated) are not accepted by ``ragas.evaluate``:
they carry their own models and are scored one sample at a time with ``metric.ascore``
(all in one event loop),
passing only the sample fields the metric's ``ascore`` signature asks for. Old-style
and collections metrics can be mixed in one list; ``llm`` and ``embeddings`` apply to
the old-style ones only.

Result: ``{"tool": "RAGAS", "n", "metrics": {name: mean}, "per_example": {...}}``.
Verified live against an installed RAGAS with an Ollama judge (night runs 09 and
30, see doc/VERIFIED.md); RAGAS changed its API between 0.1 and 0.2, and this
adapter targets 0.2+. Previously a stub returning constant metrics; the
class name and the EvaluationAdapter methods are unchanged.
"""

import asyncio
import inspect
import math
from typing import Any, Dict, List

from ai_platform.common.evaluation.base import EvaluationAdapter
from ai_platform.common.evaluation.native_evaluation_adapter import EvaluationError


class RAGASAdapter(EvaluationAdapter):
    """Runs RAGAS metrics."""

    TOOL = "RAGAS"

    def __init__(self):
        self.initialized = False
        self._ragas = None
        self._config: Dict[str, Any] = {}

    def initialize(self, config: Dict[str, Any]) -> None:
        """Import RAGAS and keep metrics and models."""
        try:
            import ragas  # pylint: disable=import-outside-toplevel
        except ImportError as exc:
            raise EvaluationError("RAGASAdapter requires: pip install ragas") from exc
        if not config.get("metrics_objects"):
            raise EvaluationError(
                "RAGASAdapter needs 'metrics_objects' (RAGAS metric instances)")
        self._ragas = ragas
        self._config = dict(config)
        self.initialized = True

    def evaluate(self, predictions: List[Any], references: List[Any], **kwargs) -> Dict[str, Any]:
        """Run ragas.evaluate and average the numeric score columns."""
        if not self.initialized:
            raise EvaluationError("RAGASAdapter is not initialized")
        n = len(predictions)
        if n != len(references):
            raise EvaluationError(f"{n} predictions but {len(references)} references")
        questions = kwargs.get("questions") or [""] * n
        contexts = kwargs.get("contexts") or [[] for _ in range(n)]
        samples = [{"user_input": q, "response": str(p), "reference": str(r),
                    "retrieved_contexts": list(c)}
                   for p, r, q, c in zip(predictions, references, questions, contexts)]
        collections = [m for m in self._config["metrics_objects"] if self._is_collections(m)]
        classic = [m for m in self._config["metrics_objects"] if not self._is_collections(m)]
        columns: Dict[str, List[Any]] = {}
        if classic:
            dataset = self._ragas.EvaluationDataset.from_list(samples)
            options = {k: self._config[k] for k in ("llm", "embeddings")
                       if self._config.get(k)}
            result = self._ragas.evaluate(dataset=dataset, metrics=classic, **options)
            frame = result.to_pandas()
            columns.update({column: frame[column].tolist() for column in frame.columns})
        if collections:
            columns.update(self._score_collections(collections, samples))
        per_example, means = {}, {}
        for column, values in columns.items():
            if values and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                              for v in values):
                per_example[column] = [float(v) for v in values]
                finite = [v for v in per_example[column] if not math.isnan(v)]
                means[column] = sum(finite) / len(finite) if finite else float("nan")
        return {"tool": self.TOOL, "n": n, "metrics": means, "per_example": per_example}

    @staticmethod
    def _is_collections(metric: Any) -> bool:
        """True for collections metrics (``ascore``, no ``single_turn_ascore``)."""
        return hasattr(metric, "ascore") and not hasattr(metric, "single_turn_ascore")

    @staticmethod
    def _metric_name(metric: Any) -> str:
        """Column name of a metric: its ``name`` attribute or the class name."""
        return str(getattr(metric, "name", None) or type(metric).__name__)

    @classmethod
    def _score_collections(cls, metrics: List[Any],
                           samples: List[Dict[str, Any]]) -> Dict[str, List[float]]:
        """Score every sample with every collections metric, using the fields its signature names.

        All calls run in ONE event loop: the async clients of the metrics' models are bound to
        the loop that first used them, so one ``asyncio.run`` per metric ends in
        "Event loop is closed".
        """
        async def run_all():
            """Await every (metric, sample) in order inside the single loop."""
            result = {}
            for metric in metrics:
                wanted = set(inspect.signature(metric.ascore).parameters)
                outcomes = []
                for sample in samples:
                    call = {k: v for k, v in sample.items() if k in wanted}
                    if inspect.iscoroutinefunction(metric.ascore):
                        outcomes.append(await metric.ascore(**call))
                    else:
                        outcomes.append(metric.ascore(**call))
                result[cls._metric_name(metric)] = [
                    float("nan") if getattr(o, "value", o) is None
                    else float(getattr(o, "value", o)) for o in outcomes]
            return result

        return asyncio.run(run_all())

    def shutdown(self) -> None:
        """Release references."""
        self._ragas = None
        self.initialized = False
