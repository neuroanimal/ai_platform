"""Langfuse adapter (https://langfuse.com), langfuse >= 3 (OpenTelemetry based) SDK.

Computes the native metrics (see ``native_evaluation_adapter.py``) and exports
them to Langfuse as one trace per ``evaluate`` call: a root span holding the
batch means, one child span per example (question as input, prediction as
output, reference and per-example scores as metadata), and one numeric score
per metric attached to the trace.

Configuration:

    client           a ready ``langfuse.Langfuse`` (tests, custom setups);
                     default ``Langfuse(public_key, secret_key, host)``
    public_key, secret_key, host   passed to ``Langfuse``; when omitted the SDK
                     reads LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY /
                     LANGFUSE_HOST
    trace_name       default "ai_platform.evaluation"; evaluate(trace_name=...)
                     overrides per call
    metrics, judge   as in NativeEvaluationAdapter

The result gets ``trace_id`` and ``trace_url`` (None when the client cannot
build one). Spans are sent in the background; ``evaluate`` calls ``flush`` so
the data has left the process when it returns.
"""

from typing import Any, Dict

from ai_platform.common.evaluation.native_evaluation_adapter import (
    EvaluationError,
    NativeEvaluationAdapter,
)


class LangfuseAdapter(NativeEvaluationAdapter):
    """Native metrics exported to Langfuse as a trace with scores."""

    TOOL = "Langfuse"

    def __init__(self):
        super().__init__()
        self._client = None
        self._owns_client = False
        self.trace_name = "ai_platform.evaluation"

    def _setup(self, config: Dict[str, Any]) -> None:
        self.trace_name = config.get("trace_name", self.trace_name)
        self._client = config.get("client")
        self._owns_client = False
        if self._client is None:
            try:
                from langfuse import Langfuse  # pylint: disable=import-outside-toplevel
            except ImportError as exc:
                raise EvaluationError("LangfuseAdapter requires: pip install langfuse") from exc
            options = {k: config[k] for k in ("public_key", "secret_key", "host")
                       if config.get(k)}
            self._client = Langfuse(**options)
            self._owns_client = True

    def _log(self, result: Dict[str, Any], kwargs: Dict[str, Any]) -> Dict[str, Any]:
        client = self._client
        questions = kwargs.get("questions") or [""] * result["n"]
        predictions = kwargs.get("predictions_text") or []
        trace_id = client.create_trace_id()
        root = client.start_observation(
            trace_context={"trace_id": trace_id},
            name=kwargs.get("trace_name", self.trace_name), as_type="span",
            input={"n": result["n"], "metrics": sorted(result["metrics"])})
        for index in range(result["n"]):
            child = root.start_observation(
                name=f"example-{index}", as_type="span",
                input=questions[index],
                output=predictions[index] if index < len(predictions) else None,
                metadata={name: values[index]
                          for name, values in result["per_example"].items()})
            child.end()
        root.update(output=result["metrics"])
        root.end()
        for name, value in result["metrics"].items():
            client.create_score(name=name, value=float(value), trace_id=trace_id,
                                data_type="NUMERIC", comment=f"ai_platform, n={result['n']}")
        client.flush()
        try:
            url = client.get_trace_url(trace_id=trace_id)
        except Exception:  # pylint: disable=broad-exception-caught
            url = None
        return {"trace_id": trace_id, "trace_url": url}

    def evaluate(self, predictions, references, **kwargs) -> Dict[str, Any]:
        """Score and export; the predictions become the output of each example span."""
        kwargs.setdefault("predictions_text", [str(p) for p in predictions])
        return super().evaluate(predictions, references, **kwargs)

    def _teardown(self) -> None:
        if self._client is not None and self._owns_client:
            self._client.shutdown()
        self._client = None
