"""Tests of ai_algorithms.automl: every installed backend on small scikit-learn datasets."""
# pylint: disable=too-many-positional-arguments,invalid-name,missing-function-docstring,import-outside-toplevel
import numpy as np
import pytest

AA = "ai_platform.backend.service_layer.ai_algorithms"


def _automl():
    return pytest.importorskip(f"{AA}.automl")


def _check(backend, task, X, y, budget, min_score):
    """Fit, check the leaderboard shape and that predict works and is sensible."""
    mod = _automl()
    if backend not in mod.available_backends():
        pytest.skip(f"{backend} is not installed")
    with mod.AutoML(backend) as automl:
        result = automl.fit(X, y, task, time_budget_s=budget)
        assert result.backend == backend and result.leaderboard
        scores = [e.score for e in result.leaderboard]
        assert scores == sorted(scores, reverse=True)
        assert all(isinstance(e.model, str) and e.fit_time_s is None or e.fit_time_s >= 0
                   for e in result.leaderboard)
        assert result.best_model
        pred = automl.predict(X[:10])
        assert pred.shape[0] == 10
        if task == "classification":
            assert (automl.predict(X) == y).mean() > min_score
        else:
            assert np.corrcoef(automl.predict(X), y)[0, 1] > min_score


def _iris():
    from sklearn.datasets import load_iris
    return load_iris(return_X_y=True)


def _diabetes():
    from sklearn.datasets import load_diabetes
    return load_diabetes(return_X_y=True)


@pytest.mark.parametrize("backend", ["sklearn", "flaml"])
def test_classification_fast_backends(backend):
    X, y = _iris()
    _check(backend, "classification", X, y, 10, 0.9)


@pytest.mark.parametrize("backend", ["sklearn", "flaml"])
def test_regression_fast_backends(backend):
    X, y = _diabetes()
    _check(backend, "regression", X, y, 10, 0.5)


def test_mljar_classification():
    X, y = _iris()
    _check("mljar", "classification", X, y, 40, 0.9)


H2O_SCRIPT = """
import sys
from sklearn.datasets import load_iris
from ai_platform.backend.service_layer.ai_algorithms.automl import AutoML
X, y = load_iris(return_X_y=True)
with AutoML("h2o") as automl:
    result = automl.fit(X, y, "classification", time_budget_s=30)
    accuracy = (automl.predict(X) == y).mean()
print("OK", len(result.leaderboard), round(float(accuracy), 3))
"""


def test_h2o_classification():
    """In its own process with a hard limit: H2O starts a JVM, and inside a
    parallel (xdist) run on 2026-12-13 it hung the whole night-run task.
    Standalone it takes about 50 s."""
    import importlib.util
    import shutil
    import subprocess
    import sys
    if importlib.util.find_spec("h2o") is None:
        pytest.skip("h2o is not installed")
    if shutil.which("java") is None:
        pytest.skip("H2O needs Java")
    try:
        run = subprocess.run([sys.executable, "-c", H2O_SCRIPT], capture_output=True,
                             text=True, timeout=180, check=False)
    except subprocess.TimeoutExpired:
        pytest.fail("H2O AutoML did not finish within 180 s")
    assert run.returncode == 0, run.stderr[-2000:]
    _, rows, accuracy = run.stdout.strip().splitlines()[-1].split()
    assert int(rows) >= 1 and float(accuracy) > 0.9


def test_errors():
    mod = _automl()
    with pytest.raises(ValueError):
        mod.AutoML("nope")
    with pytest.raises(ValueError):
        mod.AutoML("sklearn").fit([[0], [1]], [0, 1], task="clustering")
    with pytest.raises(RuntimeError):
        mod.AutoML("sklearn").predict([[0]])
