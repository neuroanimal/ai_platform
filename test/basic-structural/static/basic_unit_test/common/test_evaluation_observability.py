"""Tests of the Langfuse and Evidently adapters and of MLflow tracking of a model.

Langfuse runs against a fake client here, so these tests prove
the wiring against the langfuse >= 3 method names; the live export is in
test_langfuse_live.py. Evidently
and MLflow run for real in a temporary directory.
"""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel
import importlib.util

import numpy as np
import pytest

from ai_platform.common.evaluation.langfuse_adapter import LangfuseAdapter
from ai_platform.common.evaluation.native_evaluation_adapter import EvaluationError

PRED = ["17 razy 23 to 391.", "Nie wiem.", "12%"]
REF = ["391", "Tak.", "12%"]


class FakeSpan:
    """Span recording what was started below it and what it was updated with."""

    def __init__(self, log, **fields):
        self.log, self.name, self.fields, self.ended = log, fields["name"], fields, False
        log.append(self)

    def start_observation(self, **fields):
        return FakeSpan(self.log, **fields)

    def update(self, **fields):
        self.fields.update(fields)

    def end(self):
        self.ended = True


class FakeLangfuse:
    """The slice of ``langfuse.Langfuse`` the adapter uses."""

    def __init__(self):
        self.spans, self.scores, self.flushed, self.closed = [], [], 0, False

    def create_trace_id(self):
        return "t" * 32

    def start_observation(self, **fields):
        return FakeSpan(self.spans, **fields)

    def create_score(self, **fields):
        self.scores.append(fields)

    def get_trace_url(self, trace_id=None):
        return f"http://langfuse.invalid/trace/{trace_id}"

    def flush(self):
        self.flushed += 1

    def shutdown(self):
        self.closed = True


def test_langfuse_exports_trace_spans_and_scores():
    client = FakeLangfuse()
    ev = LangfuseAdapter()
    ev.initialize({"client": client, "metrics": ["exact_match", "contains"]})
    result = ev.evaluate(PRED, REF, questions=["a", "b", "c"], trace_name="unit")
    assert result["trace_id"] == "t" * 32
    assert result["trace_url"].endswith("t" * 32)
    root, children = client.spans[0], client.spans[1:]
    assert root.name == "unit" and root.ended and root.fields["output"] == result["metrics"]
    assert [c.name for c in children] == ["example-0", "example-1", "example-2"]
    assert children[0].fields["input"] == "a"
    assert children[1].fields["output"] == "Nie wiem."
    assert all(c.ended for c in children)
    assert {s["name"] for s in client.scores} == {"exact_match", "contains"}
    assert all(s["trace_id"] == "t" * 32 and s["data_type"] == "NUMERIC" for s in client.scores)
    assert client.flushed == 1
    ev.shutdown()
    assert not client.closed  # a client passed in is not ours to close


def test_langfuse_url_failure_is_not_fatal():
    client = FakeLangfuse()
    client.get_trace_url = lambda trace_id=None: 1 / 0
    ev = LangfuseAdapter()
    ev.initialize({"client": client, "metrics": ["exact_match"]})
    assert ev.evaluate(PRED, REF)["trace_url"] is None


def test_langfuse_real_sdk_has_the_methods_used():
    if not importlib.util.find_spec("langfuse"):
        pytest.skip("langfuse not installed")
    from langfuse import Langfuse
    for name in ("create_trace_id", "start_observation", "create_score",
                 "get_trace_url", "flush", "shutdown"):
        assert callable(getattr(Langfuse, name))


needs_evidently = pytest.mark.skipif(
    not (importlib.util.find_spec("evidently") and importlib.util.find_spec("pandas")),
    reason="evidently or pandas not installed")


@needs_evidently
def test_evidently_detects_drift_and_writes_html(tmp_path):
    import pandas as pd
    from ai_platform.common.evaluation.evidently_adapter import EvidentlyAdapter
    rng = np.random.RandomState(0)
    reference = pd.DataFrame({"x": rng.randn(300), "c": rng.choice(["a", "b"], 300)})
    current = pd.DataFrame({"x": rng.randn(300) + 2.0, "c": rng.choice(["a", "b"], 300)})
    html = tmp_path / "drift.html"
    ev = EvidentlyAdapter()
    ev.initialize({"html_path": str(html)})
    result = ev.evaluate(current, reference)
    ev.shutdown()
    assert result["per_example"]["x"]["drifted"] is True
    assert result["per_example"]["c"]["drifted"] is False
    assert result["metrics"]["drifted_columns"] == 1.0
    assert result["n_reference"] == result["n_current"] == 300
    head = html.read_text(encoding="utf-8")[:2000].lower()
    assert html.stat().st_size > 10_000 and "<html" in head


@needs_evidently
def test_evidently_no_drift_and_errors():
    import pandas as pd
    from ai_platform.common.evaluation.evidently_adapter import EvidentlyAdapter
    rng = np.random.RandomState(1)
    frame = pd.DataFrame({"x": rng.randn(200)})
    ev = EvidentlyAdapter()
    with pytest.raises(EvaluationError):
        ev.evaluate(frame, frame)  # not initialized
    ev.initialize({})
    same = ev.evaluate(frame.copy(), frame)
    assert same["dataset_drift"] is False and same["metrics"]["drifted_columns"] == 0.0
    with pytest.raises(EvaluationError):
        ev.evaluate(pd.DataFrame({"y": [1.0]}), frame)  # no common columns
    with pytest.raises(EvaluationError):
        ev.evaluate(pd.DataFrame({"x": []}), frame)  # empty


@pytest.mark.skipif(
    not (importlib.util.find_spec("mlflow") and importlib.util.find_spec("sklearn")),
    reason="mlflow or scikit-learn not installed")
def test_mlflow_tracks_an_ai_algorithms_model(tmp_path):
    import mlflow
    from ai_platform.backend.service_layer.ai_algorithms import SupervisedLearning
    rng = np.random.RandomState(0)
    X = rng.randn(120, 4)
    y = (X[:, 0] > 0).astype(int)
    result = SupervisedLearning().svm(X, y)
    uri = f"sqlite:///{tmp_path}/mlflow.db"
    mlflow.set_tracking_uri(uri)
    mlflow.create_experiment("svm", artifact_location=str(tmp_path / "art"))
    mlflow.set_experiment("svm")
    with mlflow.start_run(run_name="svm-unit") as run:
        mlflow.log_param("model", "svm")
        mlflow.log_metric("train_score", float(result.train_score))
    back = mlflow.MlflowClient(tracking_uri=uri).get_run(run.info.run_id)
    assert back.data.params["model"] == "svm"
    assert back.data.metrics["train_score"] == pytest.approx(float(result.train_score))
    assert back.data.metrics["train_score"] > 0.8
