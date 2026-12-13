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
    score_transport  "ingestion" or "sdk". The scores are sent either with
                     ``client.create_score`` ("sdk") or with a synchronous POST to
                     ``/api/public/ingestion`` ("ingestion"). Default: "ingestion"
                     when the adapter builds its own client, "sdk" for a client
                     passed in. Reason: SDK 5.x posts scores in a batch to
                     ``/api/public/scores``, which a Langfuse v3 server rejects
                     ("Invalid request data", HTTP 400, logged by the SDK thread
                     only, so the scores are silently lost); the ingestion
                     endpoint is accepted by v3 and v4 servers. Verified live
                     against langfuse/langfuse:3 (test_langfuse_live.py).
    metrics, judge   as in NativeEvaluationAdapter

The result gets ``trace_id`` and ``trace_url`` (None when the client cannot
build one). Spans are sent in the background; ``evaluate`` calls ``flush`` so
the data has left the process when it returns.
"""

import base64
import json
import os
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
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
        self._score_transport = "sdk"
        self._endpoint = None

    def _setup(self, config: Dict[str, Any]) -> None:
        self.trace_name = config.get("trace_name", self.trace_name)
        self._client = config.get("client")
        self._owns_client = False
        self._score_transport = config.get("score_transport") or (
            "sdk" if self._client is not None else "ingestion")
        if self._score_transport not in ("sdk", "ingestion"):
            raise EvaluationError("score_transport must be 'sdk' or 'ingestion'")
        if self._client is None:
            try:
                from langfuse import Langfuse  # pylint: disable=import-outside-toplevel
            except ImportError as exc:
                raise EvaluationError("LangfuseAdapter requires: pip install langfuse") from exc
            options = {k: config[k] for k in ("public_key", "secret_key", "host")
                       if config.get(k)}
            self._client = Langfuse(**options)
            self._owns_client = True
        self._endpoint = None
        if self._score_transport == "ingestion":
            public = config.get("public_key") or os.environ.get("LANGFUSE_PUBLIC_KEY")
            secret = config.get("secret_key") or os.environ.get("LANGFUSE_SECRET_KEY")
            host = config.get("host") or os.environ.get("LANGFUSE_HOST") \
                or os.environ.get("LANGFUSE_BASE_URL") or "https://cloud.langfuse.com"
            if not (public and secret):
                raise EvaluationError("score_transport='ingestion' needs public_key and "
                                      "secret_key (or LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY)")
            token = base64.b64encode(f"{public}:{secret}".encode()).decode()
            self._endpoint = (host.rstrip("/") + "/api/public/ingestion", token)

    def _post_scores(self, scores, trace_id: str) -> None:
        """Send the (name, value, comment) scores with one ingestion batch request."""
        now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        batch = [{"id": str(uuid.uuid4()), "type": "score-create", "timestamp": now,
                  "body": {"id": str(uuid.uuid4()), "traceId": trace_id, "name": name,
                           "value": value, "dataType": "NUMERIC", "comment": comment}}
                 for name, value, comment in scores]
        url, token = self._endpoint
        request = urllib.request.Request(
            url, data=json.dumps({"batch": batch}).encode(), method="POST",
            headers={"Authorization": f"Basic {token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                body = json.load(response)
        except (urllib.error.URLError, OSError) as exc:
            raise EvaluationError(f"Langfuse score upload failed: {exc}") from exc
        if body.get("errors"):
            raise EvaluationError(f"Langfuse rejected scores: {body['errors']}")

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
        comment = f"ai_platform, n={result['n']}"
        if self._score_transport == "ingestion":
            client.flush()
            self._post_scores([(name, float(value), comment)
                               for name, value in result["metrics"].items()], trace_id)
        else:
            for name, value in result["metrics"].items():
                client.create_score(name=name, value=float(value), trace_id=trace_id,
                                    data_type="NUMERIC", comment=comment)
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
