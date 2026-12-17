"""SHAP explanation: one importance value per feature, also when SHAP returns a 3-D array."""
# pylint: disable=missing-function-docstring,import-outside-toplevel,invalid-name
import pytest


def test_shap_importance_has_one_value_per_feature():
    pytest.importorskip("shap")
    from sklearn.datasets import make_classification
    from sklearn.ensemble import RandomForestClassifier
    from ai_platform.backend.service_layer.ai_algorithms import ExplainableAI

    X, y = make_classification(n_samples=120, n_features=6, random_state=0)
    forest = RandomForestClassifier(n_estimators=10, random_state=0).fit(X, y)
    result = ExplainableAI().shap_explanation(forest, X, X[:10])
    assert result.feature_importance.shape == (6,)
