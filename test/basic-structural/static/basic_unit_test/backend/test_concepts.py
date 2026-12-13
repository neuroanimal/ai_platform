"""Unit tests of the perceptron, RNN, greedy / dynamic programming and SimCLR."""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel
import itertools

import numpy as np
import pytest

pytest.importorskip("sklearn")

# pylint: disable=wrong-import-position
from sklearn.datasets import load_digits, make_blobs

from ai_platform.backend.service_layer.ai_algorithms.algorithms import (
    greedy_forward_selection, knapsack_dp, knapsack_greedy, lcs, viterbi)
from ai_platform.backend.service_layer.ai_algorithms.supervised import (
    RosenblattPerceptron, sklearn_perceptron)


# ------------------------------------------------------------------ perceptron

def test_perceptron_converges_on_separable_data():
    X, y = make_blobs(200, centers=[(-4, -4), (4, 4)], random_state=0)
    model = RosenblattPerceptron().fit(X, y)
    assert model.converged_ and model.score(X, y) == 1.0 and model.n_updates_ > 0


def test_perceptron_does_not_converge_on_xor_and_sklearn_agrees_it_fails():
    X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]] * 10, dtype=float)
    y = np.array([0, 1, 1, 0] * 10)
    model = RosenblattPerceptron(max_epochs=50).fit(X, y)
    assert not model.converged_ and model.score(X, y) < 1.0
    assert sklearn_perceptron(X, y).score(X, y) < 1.0


def test_perceptron_multiclass_one_vs_rest_and_matches_sklearn():
    X, y = make_blobs(300, centers=[(-6, 0), (6, 0), (0, 8)], random_state=1)
    own = RosenblattPerceptron().fit(X, y)
    assert own.decision_function(X).shape == (300, 3)
    assert own.score(X, y) > 0.97 and sklearn_perceptron(X, y).score(X, y) > 0.97


def test_perceptron_lr_and_string_labels():
    X, y = make_blobs(60, centers=[(-5, 0), (5, 0)], random_state=2)
    labels = np.where(y == 0, "no", "yes")
    assert set(RosenblattPerceptron(lr=0.1).fit(X, labels).predict(X)) == {"no", "yes"}


# ------------------------------------------------------------------ algorithms

def test_knapsack_dp_beats_greedy_on_the_classic_counterexample():
    values, weights = [60, 100, 120], [10, 20, 30]
    assert knapsack_greedy(values, weights, 50) == (160, [0, 1])
    assert knapsack_dp(values, weights, 50) == (220.0, [1, 2])


def test_knapsack_dp_matches_brute_force():
    rng = np.random.default_rng(0)
    values = rng.integers(1, 30, 8).tolist()
    weights = rng.integers(1, 10, 8).tolist()
    best = max(sum(values[i] for i in c) for r in range(9)
               for c in itertools.combinations(range(8), r) if sum(weights[i] for i in c) <= 20)
    total, chosen = knapsack_dp(values, weights, 20)
    assert total == best and sum(weights[i] for i in chosen) <= 20
    assert sum(values[i] for i in chosen) == best
    assert knapsack_greedy(values, weights, 20)[0] <= best


def test_knapsack_dp_rejects_non_integer_weights():
    with pytest.raises(ValueError):
        knapsack_dp([1], [1.5], 3)


def test_lcs_strings_and_lists():
    assert lcs("AGGTAB", "GXTXAYB") == "GTAB"
    assert lcs([1, 2, 3, 4], [2, 4, 5]) == [2, 4]
    assert lcs("abc", "xyz") == ""


def test_viterbi_weather_example():
    # Wikipedia's Healthy / Fever HMM: observations normal, cold, dizzy
    start = [0.6, 0.4]
    trans = [[0.7, 0.3], [0.4, 0.6]]
    emit = [[0.5, 0.4, 0.1], [0.1, 0.3, 0.6]]
    path, logp = viterbi([0, 1, 2], start, trans, emit)
    assert path == [0, 0, 1]
    assert np.isclose(np.exp(logp), 0.01512)


def test_viterbi_handles_zero_probabilities():
    path, _ = viterbi([0, 1], [1.0, 0.0], [[0.0, 1.0], [1.0, 0.0]], [[1.0, 0.0], [0.0, 1.0]])
    assert path == [0, 1]


def test_greedy_forward_selection_finds_the_informative_features():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 300)
    X = rng.normal(size=(300, 6))
    X[:, 4] += 3 * y
    X[:, 1] += 1.5 * y
    result = greedy_forward_selection(X, y, n_features=3)
    assert result.selected[0] == 4 and 1 in result.selected
    assert len(result.scores) == 3 and result.scores[0] > 0.9
    stopped = greedy_forward_selection(X, y, min_gain=0.02)
    assert len(stopped.selected) < 6


# ---------------------------------------------------------------------- RNN

def _sequences(n=240, length=12, seed=0):
    """Class 1: a rising ramp; class 0: a falling one, both noisy."""
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, n)
    t = np.linspace(-1, 1, length)
    X = np.where(y[:, None] == 1, t, -t) + rng.normal(0, 0.5, (n, length))
    return X.astype(np.float32), y


@pytest.mark.parametrize("cell", ["rnn", "gru", "lstm"])
def test_rnn_classifier_learns_ramps(cell):
    pytest.importorskip("torch")
    from ai_platform.backend.service_layer.ai_algorithms.deep_learning import RNNClassifier
    X, y = _sequences()
    model = RNNClassifier(cell=cell, hidden=16, epochs=25).fit(X[:180], y[:180])
    assert model.loss_history_[-1] < model.loss_history_[0]
    assert model.score(X[180:], y[180:]) > 0.85
    assert np.allclose(model.predict_proba(X[:5]).sum(axis=1), 1.0, atol=1e-5)


def test_rnn_classifier_variable_length_and_params():
    pytest.importorskip("torch")
    from ai_platform.backend.service_layer.ai_algorithms.deep_learning import RNNClassifier
    X, y = _sequences(n=160)
    ragged = [seq[:int(8 + i % 5)] for i, seq in enumerate(X)]
    model = RNNClassifier(epochs=25, hidden=16).fit(ragged[:120], y[:120])
    assert model.score(ragged[120:], y[120:]) > 0.8
    assert model.get_params()["cell"] == "gru"
    with pytest.raises(ValueError):
        RNNClassifier(cell="transformer")
    with pytest.raises(RuntimeError):
        RNNClassifier().predict(X)


# -------------------------------------------------------------------- SimCLR

def test_nt_xent_is_lower_for_aligned_pairs():
    torch = pytest.importorskip("torch")
    from ai_platform.backend.service_layer.ai_algorithms.deep_learning import nt_xent_loss
    z = torch.randn(16, 8)
    assert nt_xent_loss(z, z + 0.01 * torch.randn(16, 8)) < nt_xent_loss(z, torch.randn(16, 8))


def test_simclr_features_are_useful_without_labels():
    pytest.importorskip("torch")
    from ai_platform.backend.service_layer.ai_algorithms.deep_learning import SimCLR
    digits = load_digits()
    X = (digits.images / 16.0).astype(np.float32)
    y = digits.target
    model = SimCLR(epochs=15, seed=0).fit(X[:1200])   # labels never used
    assert model.loss_history_[-1] < model.loss_history_[0]
    assert model.encode(X[:10]).shape == (10, 64)
    accuracy = model.linear_probe(X[:1200], y[:1200], X[1200:], y[1200:])
    untrained = SimCLR(epochs=0).fit(X[:1200]).linear_probe(X[:1200], y[:1200], X[1200:], y[1200:])
    assert accuracy > 0.85 and accuracy > untrained  # chance 0.1, random encoder ~0.82
