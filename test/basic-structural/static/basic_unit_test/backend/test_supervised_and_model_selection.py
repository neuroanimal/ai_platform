"""Unit tests of the supervised wrappers, the own RVM, model selection,
and SVD / dictionary learning / LLE."""
# pylint: disable=invalid-name,missing-function-docstring
# X / y follow the scikit-learn naming conventions; test names say what each test checks.

import numpy as np
import pytest

pytest.importorskip("sklearn")

# pylint: disable=wrong-import-position
from sklearn.base import clone
from sklearn.datasets import load_iris, make_blobs, make_classification, make_moons, make_s_curve
from sklearn.model_selection import cross_val_score

from ai_platform.backend.service_layer.ai_algorithms.supervised import (
    RelevanceVectorClassifier,
    RelevanceVectorRegressor,
    SupervisedLearning,
    cross_validate_model,
    cross_validation_splits,
    grid_search,
    train_validation_test_split,
)


# --------------------------------------------------------------------------- RVM

def _sinc(n=100, noise=0.05, seed=0):
    rng = np.random.default_rng(seed)
    x = np.linspace(-10, 10, n).reshape(-1, 1)
    return x, np.sinc(x.ravel() / np.pi) + rng.normal(0, noise, n)


def test_rvr_fits_sinc_sparsely_and_estimates_the_noise():
    X, y = _sinc()
    model = RelevanceVectorRegressor(gamma=0.1).fit(X, y)
    rmse = np.sqrt(np.mean((model.predict(X) - np.sinc(X.ravel() / np.pi)) ** 2))
    assert rmse < 0.03
    assert len(model.relevance_) <= 15  # sparsity is the point of an RVM
    assert 1.0 / np.sqrt(model.beta_) == pytest.approx(0.05, rel=0.3)


def test_rvr_predictive_std_is_positive():
    X, y = _sinc()
    mean, std = RelevanceVectorRegressor(gamma=0.1).fit(X, y).predict(X[:5], return_std=True)
    assert mean.shape == std.shape == (5,)
    assert np.all(std > 0)


def test_rvc_binary_accuracy_sparsity_and_probabilities():
    X, y = make_moons(200, noise=0.15, random_state=0)
    model = RelevanceVectorClassifier(gamma=1.0).fit(X, y)
    assert model.score(X, y) > 0.95
    assert len(model.relevance_) <= 20
    proba = model.predict_proba(X)
    assert proba.shape == (200, 2)
    assert np.allclose(proba.sum(axis=1), 1.0)


def test_rvc_multiclass_one_vs_rest():
    X, y = load_iris(return_X_y=True)
    model = RelevanceVectorClassifier(gamma=0.5)
    assert cross_val_score(model, X, y, cv=5).mean() > 0.9


def test_rvm_is_a_well_behaved_sklearn_estimator():
    model = RelevanceVectorClassifier(kernel="rbf", gamma=0.3, max_iter=50)
    cloned = clone(model)
    assert cloned.get_params()["gamma"] == 0.3
    X, y = make_moons(80, noise=0.1, random_state=1)
    result = grid_search(model, {"gamma": [0.3, 1.0]}, X, y, n_splits=3, random_state=0)
    assert result.best_params["gamma"] in (0.3, 1.0)


# --------------------------------------------------------------- supervised wrappers

@pytest.fixture(name="blobs")
def fixture_blobs():
    return make_blobs(n_samples=150, centers=3, cluster_std=1.0, random_state=0)


@pytest.mark.parametrize("method", ["svm", "knn", "sgd", "rvm"])
def test_classifiers_separate_blobs(blobs, method):
    X, y = blobs
    kwargs = {"random_state": 0} if method == "sgd" else {}
    result = getattr(SupervisedLearning(), method)(X, y, **kwargs)
    assert result.task == "classification"
    assert result.train_score > 0.9
    assert result.model.predict(X[:3]).shape == (3,)


@pytest.mark.parametrize("method", ["svm", "knn", "sgd", "rvm"])
def test_regressors_fit_a_linear_target(method):
    rng = np.random.default_rng(0)
    X = rng.normal(size=(120, 3))
    y = X @ np.array([1.5, -2.0, 0.5]) + rng.normal(0, 0.1, 120)
    kwargs = {"random_state": 0} if method == "sgd" else {}
    if method in ("svm", "rvm"):
        kwargs["kernel"] = "linear"
    result = getattr(SupervisedLearning(), method)(X, y, task="regression", **kwargs)
    assert result.task == "regression"
    assert result.train_score > 0.9  # R^2


def test_extra_reports_model_specific_counts(blobs):
    X, y = blobs
    sl = SupervisedLearning()
    assert sl.svm(X, y).extra["n_support_vectors"] > 0
    assert sl.rvm(X, y).extra["n_relevance_vectors"] > 0
    assert sl.sgd(X, y, random_state=0).extra["n_iter"] >= 1


@pytest.mark.parametrize("variant", [
    "gaussian", "multinomial", "complement", "bernoulli", "categorical"])
def test_naive_bayes_variants(variant):
    X, y = make_blobs(200, centers=2, n_features=6, random_state=0)
    if variant != "gaussian":
        X = (X > X.mean(axis=0)).astype(int)  # non-negative / binary / categorical features
    result = SupervisedLearning().naive_bayes(X, y, variant=variant)
    assert result.train_score > 0.95


def test_unknown_task_and_variant_are_rejected(blobs):
    X, y = blobs
    with pytest.raises(ValueError):
        SupervisedLearning().svm(X, y, task="ranking")
    with pytest.raises(ValueError):
        SupervisedLearning().naive_bayes(X, y, variant="poisson")


# ----------------------------------------------------------------- model selection

def test_three_way_split_sizes_and_disjointness():
    X = np.arange(100).reshape(-1, 1)
    y = np.arange(100) % 2
    split = train_validation_test_split(X, y, test_size=0.2, validation_size=0.1, random_state=0)
    assert (len(split.X_train), len(split.X_val), len(split.X_test)) == (70, 10, 20)
    ids = np.concatenate([split.X_train, split.X_val, split.X_test]).ravel()
    assert sorted(ids) == list(range(100))


def test_split_without_validation_and_without_y():
    split = train_validation_test_split(np.arange(50).reshape(-1, 1), test_size=0.3, random_state=0)
    assert split.X_val is None and split.y_train is None
    assert (len(split.X_train), len(split.X_test)) == (35, 15)


def test_stratified_split_keeps_class_proportions():
    y = np.array([0] * 80 + [1] * 20)
    X = np.arange(100).reshape(-1, 1)
    split = train_validation_test_split(X, y, test_size=0.2, validation_size=0.2,
                                        stratify=True, random_state=0)
    for part in (split.y_train, split.y_val, split.y_test):
        assert part.mean() == pytest.approx(0.2)


@pytest.mark.parametrize("bad", [{"test_size": 0}, {"test_size": 0.6, "validation_size": 0.5},
                                 {"stratify": True}])
def test_split_rejects_bad_arguments(bad):
    with pytest.raises(ValueError):
        train_validation_test_split(np.zeros((10, 1)), **bad)


def test_cv_schemes_cover_every_sample_once():
    X, y = make_classification(60, random_state=0)
    for method in ("kfold", "stratified"):
        folds = cross_validation_splits(X, y, method=method, n_splits=5, random_state=0)
        tested = np.concatenate([test for _, test in folds])
        assert len(folds) == 5 and sorted(tested) == list(range(60))


def test_timeseries_cv_never_tests_on_the_past():
    folds = cross_validation_splits(np.zeros((50, 1)), method="timeseries", n_splits=4)
    assert len(folds) == 4
    for train, test in folds:
        assert train.max() < test.min()


def test_group_cv_keeps_groups_together():
    groups = np.repeat(np.arange(6), 5)
    folds = cross_validation_splits(np.zeros((30, 1)), method="group", n_splits=3, groups=groups)
    for train, test in folds:
        assert not set(groups[train]) & set(groups[test])
    with pytest.raises(ValueError):
        cross_validation_splits(np.zeros((30, 1)), method="group")


def test_cross_validate_model_multiple_metrics(blobs):
    X, y = blobs
    model = SupervisedLearning().knn(X, y).model
    result = cross_validate_model(model, X, y, method="stratified", n_splits=5,
                                  scoring=["accuracy", "f1_macro"], random_state=0)
    assert set(result.scores) == {"accuracy", "f1_macro"}
    assert result.n_splits == 5
    assert result.mean["accuracy"] > 0.9


def test_grid_and_randomized_search(blobs):
    X, y = blobs
    model = SupervisedLearning().svm(X, y).model
    grid = {"svc__C": [0.1, 1.0, 10.0], "svc__gamma": ["scale", 0.1]}
    exhaustive = grid_search(model, grid, X, y, n_splits=3, random_state=0)
    assert len(exhaustive.cv_results["params"]) == 6
    assert exhaustive.best_score > 0.9
    sampled = grid_search(model, grid, X, y, n_splits=3, randomized=True, n_iter=3, random_state=0)
    assert len(sampled.cv_results["params"]) == 3


# ---------------------------------------------------- SVD, dictionary learning, LLE

@pytest.fixture(name="unsupervised")
def fixture_unsupervised():
    module = pytest.importorskip(
        "ai_platform.backend.service_layer.ai_algorithms.unsupervised.unsupervised_learning")
    if not module.SKLEARN_AVAILABLE:
        pytest.skip("unsupervised_learning needs scikit-learn and tensorflow importable")
    return module.UnsupervisedLearning()


def test_exact_svd_reconstructs_the_matrix(unsupervised):
    X = np.random.default_rng(0).normal(size=(20, 5))
    result = unsupervised.svd(X, truncated=False)
    assert np.allclose(result.transformed_data @ result.components, X)
    assert np.all(np.diff(result.singular_values) <= 0)
    assert result.explained_variance.sum() == pytest.approx(1.0)


def test_truncated_svd_matches_exact_singular_values(unsupervised):
    X = np.random.default_rng(1).normal(size=(30, 6))
    exact = np.linalg.svd(X, compute_uv=False)[:3]
    result = unsupervised.svd(X, n_components=3, algorithm="arpack")
    assert np.allclose(result.singular_values, exact)
    assert result.transformed_data.shape == (30, 3)


def test_dictionary_learning_gives_sparse_codes(unsupervised):
    X = np.random.default_rng(2).normal(size=(40, 8))
    for mini_batch in (False, True):
        result = unsupervised.dictionary_learning(X, n_components=6, alpha=0.5,
                                                  mini_batch=mini_batch, random_state=0)
        assert result.transformed_data.shape == (40, 6)
        assert result.components.shape == (6, 8)
        assert np.mean(result.transformed_data == 0) > 0.2
        assert 0 < result.reconstruction_error < 1


def test_lle_unrolls_s_curve(unsupervised):
    X, position = make_s_curve(800, noise=0.05, random_state=0)
    result = unsupervised.lle(X, n_components=2, n_neighbors=12, method="modified", random_state=0)
    assert result.transformed_data.shape == (800, 2)
    assert result.reconstruction_error is not None
    # The curve's intrinsic coordinate must be recoverable from one embedding axis.
    best = max(abs(np.corrcoef(result.transformed_data[:, i], position)[0, 1]) for i in range(2))
    assert best > 0.95


# ------------------------------------------------------------------- unified API

def test_unified_api_exposes_the_new_methods(blobs):
    api_module = pytest.importorskip(
        "ai_platform.backend.service_layer.ai_algorithms.ai_algorithms_api")
    api = api_module.AIAlgorithmsAPI()
    X, y = blobs
    methods = api.get_available_methods()
    assert set(methods["supervised"]) == {"svm", "knn", "naive_bayes", "sgd", "rvm"}
    assert {"svd", "dictionary_learning", "lle"} <= set(methods["dimensionality_reduction"])
    assert api.fit_supervised(X, y, method="naive_bayes").train_score > 0.9
    assert api.reduce_dimensions(X, method="svd", n_components=1).transformed_data.shape == (150, 1)
    split = api.split_dataset(X, y, test_size=0.2, validation_size=0.2, random_state=0)
    assert len(split.X_val) == 30
    assert len(api.cross_validation_splits(X, y, method="stratified", n_splits=3)) == 3
    with pytest.raises(ValueError):
        api.fit_supervised(X, y, method="perceptron")
