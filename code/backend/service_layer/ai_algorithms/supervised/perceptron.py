"""
Rosenblatt perceptron - own implementation (numpy) and scikit-learn's.

``RosenblattPerceptron`` is the classic online rule: for every sample whose
sign is wrong, ``w += lr * (y - y_hat) * x`` (``y`` in {0, 1}). It converges
(in finitely many updates) only when the classes are linearly separable;
``converged_`` tells whether an epoch without any mistake was reached, and
``n_updates_`` counts the weight updates. More than two classes are handled
one-vs-rest. ``sklearn_perceptron`` wraps ``sklearn.linear_model.Perceptron``
for comparison. Both have the scikit-learn interface.
"""
# pylint: disable=invalid-name,attribute-defined-outside-init,too-many-positional-arguments,too-many-instance-attributes
# X / y and fitted attributes set in fit() follow the scikit-learn estimator conventions.
import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.linear_model import Perceptron
from sklearn.utils.validation import check_array, check_is_fitted, check_X_y


class RosenblattPerceptron(BaseEstimator, ClassifierMixin):
    """Single-layer perceptron trained with the Rosenblatt rule."""

    def __init__(self, lr: float = 1.0, max_epochs: int = 100, shuffle: bool = True,
                 random_state: int = 0):
        self.lr = lr
        self.max_epochs = max_epochs
        self.shuffle = shuffle
        self.random_state = random_state

    def _fit_binary(self, X: np.ndarray, t: np.ndarray, rng):
        """Train one weight vector (bias last) on 0/1 targets ``t``."""
        w = np.zeros(X.shape[1] + 1)
        Xb = np.hstack([X, np.ones((len(X), 1))])
        updates, converged = 0, False
        for _ in range(self.max_epochs):
            order = rng.permutation(len(Xb)) if self.shuffle else np.arange(len(Xb))
            mistakes = 0
            for i in order:
                out = 1.0 if Xb[i] @ w > 0 else 0.0
                if out != t[i]:
                    w += self.lr * (t[i] - out) * Xb[i]
                    mistakes += 1
            updates += mistakes
            if mistakes == 0:
                converged = True
                break
        return w, updates, converged

    def fit(self, X, y) -> "RosenblattPerceptron":
        """Train on ``X`` (N, F) and labels ``y``."""
        X, y = check_X_y(X, y)
        self.classes_, y_idx = np.unique(y, return_inverse=True)
        rng = np.random.default_rng(self.random_state)
        n_models = 1 if len(self.classes_) == 2 else len(self.classes_)
        weights, self.n_updates_, flags = [], 0, []
        for k in range(n_models):
            target = (y_idx == (1 if n_models == 1 else k)).astype(float)
            w, updates, converged = self._fit_binary(X, target, rng)
            weights.append(w)
            self.n_updates_ += updates
            flags.append(converged)
        W = np.array(weights)
        self.coef_, self.intercept_ = W[:, :-1], W[:, -1]
        self.converged_ = all(flags)
        self.n_features_in_ = X.shape[1]
        return self

    def decision_function(self, X) -> np.ndarray:
        """Signed score ``w.x + b`` (1-D for two classes, else one column per class)."""
        check_is_fitted(self, "coef_")
        scores = check_array(X) @ self.coef_.T + self.intercept_
        return scores.ravel() if scores.shape[1] == 1 else scores

    def predict(self, X) -> np.ndarray:
        """Predicted class of every row."""
        scores = self.decision_function(X)
        if scores.ndim == 1:
            return self.classes_[(scores > 0).astype(int)]
        return self.classes_[np.argmax(scores, axis=1)]


def sklearn_perceptron(X, y, **params) -> Perceptron:
    """Fit and return ``sklearn.linear_model.Perceptron`` (``params`` go to the constructor)."""
    params.setdefault("random_state", 0)
    return Perceptron(**params).fit(X, y)
