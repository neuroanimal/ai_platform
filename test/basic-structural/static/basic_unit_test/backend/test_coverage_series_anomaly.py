# pylint: disable=line-too-long
"""Behaviour of ``anomaly_detection`` and ``time_series_forecasting`` of ai_algorithms.

Real scikit-learn, ruptures, PyOD and statsmodels are used where they are installed (they are small and need no
download); Prophet and TensorFlow are replaced by fakes, so the data preparation, the recursive forecast loop
and the error paths are checked without training a network.
"""
# pylint: disable=missing-function-docstring,missing-class-docstring,unused-argument,protected-access
# pylint: disable=too-few-public-methods,invalid-name,import-error,no-name-in-module
import types
import warnings

import numpy as np
import pandas as pd
import pytest

from ai_platform.backend.service_layer.ai_algorithms.anomaly_detection import anomaly_detection as ad
from ai_platform.backend.service_layer.ai_algorithms.time_series import time_series_forecasting as ts


# ----------------------------------------------------------------------------- anomaly detection
def _series(n=120, spike_at=(60,), size=12.0):
    data = np.random.default_rng(0).normal(0, 1, n)
    for i in spike_at:
        data[i] += size
    return data


def _blob_with_outliers():
    data = np.random.default_rng(1).normal(0, 1, (200, 2))
    data[:3] += 9
    return data


def test_isolation_forest_flags_planted_outliers_with_lowest_scores():
    result = ad.AnomalyDetection().isolation_forest(_blob_with_outliers(), contamination=0.015)
    assert {0, 1, 2} <= set(result.anomalies) and len(result.anomalies) <= 4
    assert result.anomaly_scores[:3].max() < np.median(result.anomaly_scores)      # sklearn: low = anomalous
    assert result.threshold == pytest.approx(np.percentile(result.anomaly_scores, 1.5))


def test_one_class_svm_flags_far_points_and_threshold_is_zero():
    result = ad.AnomalyDetection().one_class_svm(_blob_with_outliers())
    assert {0, 1, 2} <= set(result.anomalies) and result.threshold == 0.0


def test_sklearn_methods_name_the_missing_package(monkeypatch):
    monkeypatch.setattr(ad, "SKLEARN_AVAILABLE", False)
    for call in (ad.AnomalyDetection().isolation_forest, ad.AnomalyDetection().one_class_svm):
        with pytest.raises(ImportError, match="scikit-learn"):
            call(np.zeros((5, 2)))


def test_spc_flags_a_spike_and_scores_are_distances_beyond_the_limits():
    data = _series()
    result = ad.AnomalyDetection().spc_control_chart(data, window_size=20, sigma_level=3.0)
    assert 60 in result.anomalies
    assert (result.anomaly_scores >= 0).all() and result.anomaly_scores[60] > 0
    assert (result.anomaly_scores[result.anomalies] > 0).all()


def test_spc_quiet_series_has_no_anomalies_after_the_warm_up():
    flat = np.linspace(0, 1, 100) * 0 + 5
    assert len(ad.AnomalyDetection().spc_control_chart(flat, window_size=10).anomalies) == 0


@pytest.mark.parametrize("method", ["zscore", "modified_zscore", "iqr"])
def test_statistical_methods_find_the_spike_and_only_the_spike(method):
    data = _series(spike_at=(60,), size=15.0)
    result = ad.AnomalyDetection().statistical_anomaly(data, method=method, threshold=3.5)
    assert 60 in result.anomalies
    assert len(result.anomalies) <= 3
    assert result.anomaly_scores.shape == data.shape and result.threshold == 3.5


def test_statistical_iqr_scores_are_zero_inside_the_fences():
    data = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 100.0])
    result = ad.AnomalyDetection().statistical_anomaly(data, method="iqr")
    assert list(result.anomalies) == [5] and (result.anomaly_scores[:5] == 0).all()


def test_statistical_rejects_unknown_method():
    with pytest.raises(ValueError, match="Unknown method: median"):
        ad.AnomalyDetection().statistical_anomaly(np.arange(5.0), method="median")


def test_zscore_of_a_constant_series_gives_nan_scores_and_no_anomalies():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = ad.AnomalyDetection().statistical_anomaly(np.full(10, 4.0))
    assert len(result.anomalies) == 0 and np.isnan(result.anomaly_scores).all()


def test_ensemble_needs_agreement_of_the_majority():
    data = _blob_with_outliers()
    result = ad.AnomalyDetection().ensemble_anomaly(data, methods=["isolation_forest", "one_class_svm"])
    assert {0, 1, 2} <= set(result.anomalies)              # both of two must agree (> 1 vote)
    assert result.anomaly_scores.shape == (200,) and 0.0 <= result.anomaly_scores.min() <= result.anomaly_scores.max() <= 1.0


def test_ensemble_on_a_plain_series_with_statistical_methods():
    result = ad.AnomalyDetection().ensemble_anomaly(_series(), methods=["statistical", "spc"])
    assert 60 in result.anomalies
    assert result.threshold == pytest.approx(np.percentile(result.anomaly_scores, 90))


def test_ensemble_ignores_unknown_method_names_and_fails_when_none_is_usable():
    detector = ad.AnomalyDetection()
    result = detector.ensemble_anomaly(_series(), methods=["bogus", "statistical"])
    assert result.anomaly_scores.shape == (120,)
    with pytest.raises(RuntimeError, match="No anomaly detection methods"):
        detector.ensemble_anomaly(_series(), methods=["bogus"])


@pytest.mark.xfail(strict=True, reason="ensemble_anomaly counts the majority against ALL requested methods, "
                                       "also against those that were skipped, so one working method of two "
                                       "can never reach the threshold")
def test_ensemble_majority_is_taken_over_the_methods_that_ran():
    result = ad.AnomalyDetection().ensemble_anomaly(_series(), methods=["bogus", "statistical"])
    assert 60 in result.anomalies


def test_ensemble_without_sklearn_raises_when_nothing_else_is_requested(monkeypatch):
    monkeypatch.setattr(ad, "SKLEARN_AVAILABLE", False)
    with pytest.raises(RuntimeError, match="No anomaly detection methods"):
        ad.AnomalyDetection().ensemble_anomaly(_blob_with_outliers(), methods=["isolation_forest", "one_class_svm"])


def test_changepoint_finds_a_level_shift_and_drops_the_series_end():
    data = np.concatenate([np.random.default_rng(0).normal(0, 0.2, 60), np.random.default_rng(1).normal(5, 0.2, 60)])
    for model in ("rbf", "normal", "l2"):
        points = ad.AnomalyDetection().bayesian_changepoint(data.reshape(-1, 1), model=model).change_points
        assert len(points) >= 1 and abs(int(points[0]) - 60) <= 3, model
        assert len(data) not in points


def test_changepoint_needs_ruptures(monkeypatch):
    monkeypatch.setattr(ad, "RUPTURES_AVAILABLE", False)
    with pytest.raises(ImportError, match="ruptures"):
        ad.AnomalyDetection().bayesian_changepoint(np.zeros(10))


def test_pyod_rejects_unknown_method_and_flags_outliers_with_ecod():
    with pytest.raises(ValueError, match="Unknown PyOD method"):
        ad.AnomalyDetection().pyod_detector(np.zeros((5, 2)), method="nope")
    pytest.importorskip("pyod")
    data = _blob_with_outliers()
    result = ad.AnomalyDetection().pyod_detector(data, method="ecod", contamination=0.02)
    assert {0, 1, 2} <= set(result.anomalies)
    assert result.anomaly_scores[:3].min() > np.median(result.anomaly_scores)      # PyOD: high = anomalous
    assert isinstance(result.threshold, float)


# ----------------------------------------------------------------------------- forecasting
def _trend(n=80):
    t = np.arange(n)
    return 10 + 0.5 * t + np.random.default_rng(0).normal(0, 0.1, n)


def test_arima_continues_the_trend_with_a_widening_interval():
    result = ts.TimeSeriesForecasting().arima(_trend(), order=(1, 1, 0), steps=6)
    assert len(result.predictions) == 6 and result.confidence_intervals.shape == (6, 2)
    assert result.predictions[-1] > _trend()[-1]
    width = result.confidence_intervals[:, 1] - result.confidence_intervals[:, 0]
    assert width[-1] > width[0] and set(result.model_params) == {"aic", "bic"}


def test_sarima_follows_a_seasonal_pattern():
    t = np.arange(96)
    data = 5 + np.tile([0.0, 3.0, 0.0, -3.0], 24) + np.random.default_rng(0).normal(0, 0.05, 96)
    result = ts.TimeSeriesForecasting().sarima(data, order=(0, 0, 0), seasonal_order=(1, 0, 0, 4), steps=4)
    assert len(result.predictions) == 4
    assert np.argmax(result.predictions) == 1 and np.argmin(result.predictions) == 3, t[:1]


def test_statsmodels_methods_name_the_missing_package(monkeypatch):
    monkeypatch.setattr(ts, "STATSMODELS_AVAILABLE", False)
    for call in (ts.TimeSeriesForecasting().arima, ts.TimeSeriesForecasting().sarima):
        with pytest.raises(ImportError, match="statsmodels"):
            call(np.arange(30.0))


def test_prophet_renames_columns_and_returns_interval(monkeypatch):
    seen = {}

    class FakeProphet:
        def __init__(self, **kwargs):
            seen["kwargs"] = kwargs

        n = 0

        def fit(self, data):
            seen["columns"] = list(data.columns)
            self.n = len(data)

        def make_future_dataframe(self, periods):
            return pd.DataFrame({"ds": range(self.n + periods)})

        def predict(self, future):
            n = len(future)
            return pd.DataFrame({"yhat": np.arange(n, dtype=float), "yhat_lower": np.arange(n) - 1.0,
                                 "yhat_upper": np.arange(n) + 1.0})

    monkeypatch.setattr(ts, "Prophet", FakeProphet, raising=False)
    monkeypatch.setattr(ts, "PROPHET_AVAILABLE", True)
    original = pd.DataFrame({"date": pd.date_range("2026-01-01", periods=5), "value": range(5)})
    result = ts.TimeSeriesForecasting().prophet(original, periods=3, seasonality_mode="additive")
    assert seen["columns"] == ["ds", "y"] and list(original.columns) == ["date", "value"]   # the input is not renamed
    assert seen["kwargs"] == {"seasonality_mode": "additive"}
    assert len(result.predictions) == 8 and result.confidence_intervals.shape == (8, 2)


def test_prophet_needs_the_package(monkeypatch):
    monkeypatch.setattr(ts, "PROPHET_AVAILABLE", False)
    with pytest.raises(ImportError, match="prophet"):
        ts.TimeSeriesForecasting().prophet(pd.DataFrame({"ds": [1], "y": [1]}))


def test_prepare_data_makes_sliding_windows():
    x, y = ts.TimeSeriesForecasting()._prepare_lstm_data(np.arange(10.0), 4)
    assert x.shape == (6, 4, 1) and list(y) == [4, 5, 6, 7, 8, 9]
    assert list(x[0, :, 0]) == [0, 1, 2, 3] and list(x[-1, :, 0]) == [5, 6, 7, 8]


class _FakeTensor:
    def __add__(self, other):
        return _FakeTensor()


class _FakeLayer:
    def __call__(self, *args, **kwargs):
        return _FakeTensor()


class _FakeModel:
    """Records fit and returns 100, 101, ... from predict, noting what it was fed."""

    instances = []

    def __init__(self, *args, **kwargs):
        self.fed, self.fit_args, self.compiled = [], None, None
        _FakeModel.instances.append(self)

    def compile(self, **kwargs):
        self.compiled = kwargs

    def fit(self, x, y, epochs, verbose):
        self.fit_args = (x.shape, y.shape, epochs)

    def predict(self, sequence, verbose):
        self.fed.append(float(sequence[0, -1, 0]))
        return np.array([[100.0 + len(self.fed) - 1]])


def _fake_tf():
    layers = types.SimpleNamespace(**{n: (lambda *a, **k: _FakeLayer())
                                      for n in ("LSTM", "Dense", "MultiHeadAttention", "Dropout",
                                                "LayerNormalization", "GlobalAveragePooling1D")})
    layers.Input = lambda shape: _FakeTensor()
    return types.SimpleNamespace(keras=types.SimpleNamespace(Sequential=lambda items: _FakeModel(), Model=_FakeModel,
                                                             layers=layers))


@pytest.mark.parametrize("method,window", [("lstm", "lookback"), ("temporal_transformer", "seq_len")])
def test_neural_forecasts_feed_each_prediction_back_into_the_window(monkeypatch, method, window):
    _FakeModel.instances.clear()
    monkeypatch.setattr(ts, "TF_AVAILABLE", True)
    monkeypatch.setattr(ts, "require", lambda name, pip=None: _fake_tf())
    data = np.arange(30.0)
    result = getattr(ts.TimeSeriesForecasting(), method)(data, steps=3, epochs=2, **{window: 5})
    model = _FakeModel.instances[-1]
    assert model.fit_args == ((25, 5, 1), (25,), 2) and model.compiled == {"optimizer": "adam", "loss": "mse"}
    assert list(result.predictions) == [100.0, 101.0, 102.0]
    assert model.fed == [29.0, 100.0, 101.0]               # last real value first, then its own predictions


@pytest.mark.parametrize("method", ["lstm", "temporal_transformer"])
def test_neural_forecasts_need_tensorflow(monkeypatch, method):
    monkeypatch.setattr(ts, "TF_AVAILABLE", False)
    with pytest.raises(ImportError, match="tensorflow"):
        getattr(ts.TimeSeriesForecasting(), method)(np.arange(100.0))
