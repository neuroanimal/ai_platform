"""Regression tests for defects found in ExplainableAI by night-run task 01.

LIME crashed on feature importances (the names in ``as_list`` are conditions such
as ``a > 0.68``, not feature names), ``build_scm`` used the removed pgmpy
``BayesianNetwork`` and the PC algorithm raised a pgmpy FutureWarning when run.
"""
# pylint: disable=missing-function-docstring,invalid-name,import-outside-toplevel,wrong-import-position
# pylint: disable=no-name-in-module,no-member,too-few-public-methods,import-error
import warnings

import numpy as np
import pytest

pytest.importorskip("sklearn")
from ai_platform.backend.service_layer.ai_algorithms.explainable_ai import (  # noqa: E402
    explainable_ai as xai)

NAMES = ["a", "b", "c"]


@pytest.fixture(name="data")
def _data():
    rng = np.random.RandomState(0)
    x = rng.randn(150, 3)
    y = (x[:, 0] > 0).astype(int)
    return x, y


def test_lime_feature_importance_by_feature_index(data):
    pytest.importorskip("lime")
    from sklearn.ensemble import RandomForestClassifier
    x, y = data
    model = RandomForestClassifier(n_estimators=5, random_state=0).fit(x, y)
    result = xai.ExplainableAI().lime_explanation(model, x, x[:3], NAMES)
    assert result.feature_importance.shape == (3,)
    assert np.any(result.feature_importance != 0)


def test_lime_regression_mode(data):
    pytest.importorskip("lime")
    from sklearn.linear_model import LinearRegression
    x, _ = data
    model = LinearRegression().fit(x, x[:, 0] * 2)
    result = xai.ExplainableAI().lime_explanation(model, x, x[:3], NAMES, mode="regression")
    assert result.feature_importance.shape == (3,)
    assert np.argmax(np.abs(result.feature_importance)) == 0


def test_build_scm_uses_current_pgmpy_api(data):
    pytest.importorskip("pgmpy")
    pytest.importorskip("networkx")
    x, _ = data
    result = xai.ExplainableAI().build_scm(x, NAMES, [("a", "b"), ("b", "c")])
    assert result.edges == [("a", "b"), ("b", "c")]
    assert set(result.graph.edges()) == {("a", "b"), ("b", "c")}
    assert "a -> b" in result.causal_effects


def test_pc_runs_without_future_warning(data):
    pytest.importorskip("pgmpy")
    pytest.importorskip("networkx")
    x, _ = data
    x = np.column_stack([x[:, 0], x[:, 0] + 0.1 * x[:, 1], x[:, 2]])
    with warnings.catch_warnings():
        warnings.simplefilter("error", FutureWarning)
        result = xai.ExplainableAI().causal_discovery_pc(x, NAMES)
    assert set(result.graph.nodes()) == set(NAMES)
    assert all(isinstance(edge, tuple) and len(edge) == 2 for edge in result.edges)


def test_attribution_survives_failing_model():
    class Broken:
        """Model whose predict always fails."""
        def predict(self, _rows):
            raise RuntimeError("boom")

    x = np.ones((2, 3))
    for method in ("gradient", "integrated_gradients"):
        result = xai.ExplainableAI().feature_attribution(Broken(), x, method=method)
        assert np.all(result.feature_importance == 0)
