# pylint: disable=invalid-name,line-too-long,import-error,missing-function-docstring,import-outside-toplevel
"""Tests that need packages of the Python 3.11 venv ``~/repo/.venv.ai311``.

PyCaret and datapane do not install on Python 3.13; they skip in the other venvs and
run with ``/home/estagrz/repo/.venv.ai311/bin/python -m pytest``. auto-sklearn does not
install even there (see ``PYTHON_VERSIONS.md``), so its backend stays unverified.
"""
import warnings

import numpy as np
import pytest

warnings.filterwarnings("ignore")


@pytest.mark.parametrize("task", ["classification", "regression"])
def test_automl_pycaret_backend(task):
    pytest.importorskip("pycaret")
    from ai_platform.backend.service_layer.ai_algorithms.automl.automl import AutoML, available_backends
    assert "pycaret" in available_backends()
    X = np.random.default_rng(0).standard_normal((150, 4))
    y = (X[:, 0] + X[:, 1] > 0).astype(int) if task == "classification" else X[:, 0] * 2 + X[:, 1]
    with AutoML("pycaret") as automl:
        result = automl.fit(X, y, task, time_budget_s=60)
        assert result.backend == "pycaret" and result.leaderboard
        assert result.leaderboard[0].score > 0.8
        assert len(automl.predict(X[:5])) == 5
