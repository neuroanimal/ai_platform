"""
Supervised Learning Algorithms - minimal API wrappers.

SVM, k-NN, Naive Bayes and SGD come from scikit-learn; the Relevance Vector
Machine is our own implementation (``rvm.py``), as scikit-learn has none.

Every method fits and returns a ``SupervisedResult`` holding the fitted model,
so the model can be passed on to ``model_selection`` (cross-validation, grid
search) or to the explainable AI wrappers. Distance- and margin-based models
(SVM, k-NN, SGD, RVM) are by default wrapped in a pipeline with
``StandardScaler``, because they are sensitive to feature scale; pass
``scale=False`` to fit on the raw features.
"""
# pylint: disable=invalid-name,too-many-positional-arguments
# X / y / C follow the scikit-learn naming conventions.
from dataclasses import dataclass
from typing import Any, Optional

import numpy as np
from sklearn.linear_model import SGDClassifier, SGDRegressor
from sklearn.naive_bayes import (
    BernoulliNB,
    CategoricalNB,
    ComplementNB,
    GaussianNB,
    MultinomialNB,
)
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, SVR

from .rvm import RelevanceVectorClassifier, RelevanceVectorRegressor

TASKS = ("classification", "regression")
NAIVE_BAYES_VARIANTS = {
    "gaussian": GaussianNB,
    "multinomial": MultinomialNB,
    "complement": ComplementNB,
    "bernoulli": BernoulliNB,
    "categorical": CategoricalNB,
}


@dataclass
class SupervisedResult:
    """A fitted supervised model and its score on the training data."""
    model: Any
    task: str
    train_score: float
    n_samples: int
    extra: Optional[dict] = None


def _check_task(task: str) -> None:
    """Reject anything that is not a known task name."""
    if task not in TASKS:
        raise ValueError(f"Unknown task: {task}; known: {', '.join(TASKS)}")


def _fit(estimator, X, y, task: str, scale: bool, extra: Optional[dict] = None) -> SupervisedResult:
    """Optionally prepend a StandardScaler, fit, and wrap the result."""
    model = make_pipeline(StandardScaler(), estimator) if scale else estimator
    model.fit(X, y)
    return SupervisedResult(model=model, task=task, train_score=float(model.score(X, y)),
                            n_samples=int(np.shape(X)[0]), extra=extra)


class SupervisedLearning:
    """Minimal wrappers for supervised learning algorithms."""

    def svm(self, X, y, task: str = "classification", kernel: str = "rbf", C: float = 1.0,
            scale: bool = True, **kwargs) -> SupervisedResult:
        """Support Vector Machine: SVC for classification, SVR for regression."""
        _check_task(task)
        est = SVC(kernel=kernel, C=C, **kwargs) if task == "classification" \
            else SVR(kernel=kernel, C=C, **kwargs)
        result = _fit(est, X, y, task, scale)
        fitted = result.model[-1] if scale else result.model
        result.extra = {"n_support_vectors": int(len(fitted.support_))}
        return result

    def knn(self, X, y, task: str = "classification", n_neighbors: int = 5,
            weights: str = "uniform", scale: bool = True, **kwargs) -> SupervisedResult:
        """k-Nearest Neighbours classifier or regressor."""
        _check_task(task)
        cls = KNeighborsClassifier if task == "classification" else KNeighborsRegressor
        return _fit(cls(n_neighbors=n_neighbors, weights=weights, **kwargs), X, y, task, scale)

    def naive_bayes(self, X, y, variant: str = "gaussian", **kwargs) -> SupervisedResult:
        """Naive Bayes classifier.

        ``gaussian`` for continuous features, ``multinomial`` / ``complement`` for
        counts (e.g. bag of words), ``bernoulli`` for binary features,
        ``categorical`` for integer-coded categories. Never scaled: count-based
        variants require non-negative inputs.
        """
        if variant not in NAIVE_BAYES_VARIANTS:
            raise ValueError(f"Unknown Naive Bayes variant: {variant}; "
                             f"known: {', '.join(NAIVE_BAYES_VARIANTS)}")
        return _fit(NAIVE_BAYES_VARIANTS[variant](**kwargs), X, y, "classification", scale=False)

    def sgd(self, X, y, task: str = "classification", loss: Optional[str] = None,
            penalty: str = "l2", alpha: float = 1e-4, max_iter: int = 1000,
            random_state: Optional[int] = None, scale: bool = True, **kwargs) -> SupervisedResult:
        """Linear model trained by Stochastic Gradient Descent.

        Default ``loss`` is ``hinge`` (linear SVM) for classification and
        ``squared_error`` for regression; ``log_loss`` gives logistic regression.
        """
        _check_task(task)
        if task == "classification":
            est = SGDClassifier(loss=loss or "hinge", penalty=penalty, alpha=alpha,
                                max_iter=max_iter, random_state=random_state, **kwargs)
        else:
            est = SGDRegressor(loss=loss or "squared_error", penalty=penalty, alpha=alpha,
                               max_iter=max_iter, random_state=random_state, **kwargs)
        result = _fit(est, X, y, task, scale)
        fitted = result.model[-1] if scale else result.model
        result.extra = {"n_iter": int(np.max(fitted.n_iter_))}
        return result

    def rvm(self, X, y, task: str = "classification", kernel: str = "rbf",
            gamma: Optional[float] = None, scale: bool = True, **kwargs) -> SupervisedResult:
        """Relevance Vector Machine (own implementation, see ``rvm.py``)."""
        _check_task(task)
        cls = RelevanceVectorClassifier if task == "classification" else RelevanceVectorRegressor
        result = _fit(cls(kernel=kernel, gamma=gamma, **kwargs), X, y, task, scale)
        fitted = result.model[-1] if scale else result.model
        result.extra = {"n_relevance_vectors": int(len(fitted.relevance_))}
        return result
