"""
Relevance Vector Machine (Tipping, 2001) - own implementation.

scikit-learn has no RVM, so this module implements the sparse Bayesian model
directly on numpy, as scikit-learn compatible estimators (they work with
``cross_val_score``, ``GridSearchCV`` and pipelines):

- ``RelevanceVectorRegressor``: Gaussian likelihood, noise precision ``beta``
  re-estimated during the fit.
- ``RelevanceVectorClassifier``: Bernoulli likelihood with a Laplace
  approximation of the posterior (IRLS / Newton steps for the mode). Binary
  natively; more than two classes are handled one-vs-rest.

Training uses the fast marginal likelihood maximisation of Tipping & Faul
(2003): start from one basis function and, at each step, add, re-estimate or
delete the single basis whose action increases the log marginal likelihood the
most. Bases never added keep an infinite weight precision ``alpha``, so the
model is sparse by construction. (The plain MacKay re-estimation of every
``alpha`` stalls on strongly collinear RBF bases - their precisions freeze around
1e6-1e8 instead of diverging - which is why it is not used.)

Basis functions are kernel columns centred on the training samples plus a
bias column; columns are scaled to unit norm for conditioning. The samples whose
bases end up in the model are the "relevance vectors" (``relevance_``,
``relevance_vectors_``).
"""
# pylint: disable=invalid-name,attribute-defined-outside-init,too-many-positional-arguments,too-many-instance-attributes
# X / y and fitted attributes set in fit() follow the scikit-learn estimator conventions.
from typing import Optional

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin, RegressorMixin
from sklearn.metrics.pairwise import pairwise_kernels
from sklearn.multiclass import OneVsRestClassifier
from sklearn.utils.multiclass import unique_labels
from sklearn.utils.validation import check_array, check_is_fitted, check_X_y

_EPS = 1e-12


class _RVMBase(BaseEstimator):
    """Shared kernel handling and the fast sparse Bayesian learning step."""

    def __init__(self, kernel: str = "rbf", gamma: Optional[float] = None,
                 degree: int = 3, coef0: float = 1.0, max_iter: int = 1000,
                 tol: float = 1e-6, fit_bias: bool = True):
        self.kernel = kernel
        self.gamma = gamma
        self.degree = degree
        self.coef0 = coef0
        self.max_iter = max_iter
        self.tol = tol
        self.fit_bias = fit_bias

    def _kernel_params(self) -> dict:
        """Keyword arguments understood by ``pairwise_kernels`` for the chosen kernel."""
        if self.kernel == "rbf":
            return {"gamma": self.gamma}
        if self.kernel == "poly":
            return {"gamma": self.gamma, "degree": self.degree, "coef0": self.coef0}
        if self.kernel == "sigmoid":
            return {"gamma": self.gamma, "coef0": self.coef0}
        return {}

    def _design(self, X: np.ndarray, centres: np.ndarray, with_bias: bool) -> np.ndarray:
        """Design matrix: one kernel column per centre, plus the bias column first."""
        phi = pairwise_kernels(X, centres, metric=self.kernel, **self._kernel_params())
        if with_bias:
            phi = np.hstack([np.ones((X.shape[0], 1)), phi])
        return phi

    @staticmethod
    def _statistics(phi, b, t_hat, active, alpha):
        """Posterior of the active bases and the sparsity/quality factors S, Q of all bases.

        ``b`` is the per-sample noise precision (constant ``beta`` for regression,
        ``y(1-y)`` for classification) and ``t_hat`` the (effective) targets.
        """
        pa = phi[:, active]
        b_pa = pa * b[:, None]
        hessian = np.diag(alpha[active]) + pa.T @ b_pa
        chol = np.linalg.cholesky(hessian + _EPS * np.eye(hessian.shape[0]))
        chol_inv = np.linalg.inv(chol)
        sigma = chol_inv.T @ chol_inv
        mu = sigma @ (b_pa.T @ t_hat)
        cross = b_pa.T @ phi  # Phi_a^T B Phi
        big_s = np.einsum("nm,nm->m", phi, phi * b[:, None]) - np.einsum(
            "am,am->m", cross, sigma @ cross)
        big_q = (phi * b[:, None]).T @ t_hat - cross.T @ mu
        return mu, sigma, big_s, big_q

    @staticmethod
    def _best_action(alpha, active, big_s, big_q):
        """Index and new alpha of the add / re-estimate / delete step with the largest gain."""
        alpha_act = alpha[active]
        s, q = big_s.copy(), big_q.copy()
        denom = np.maximum(alpha_act - big_s[active], _EPS)
        s[active] = alpha_act * big_s[active] / denom
        q[active] = alpha_act * big_q[active] / denom
        theta = q ** 2 - s
        gain = np.full(alpha.shape, -np.inf)
        new_alpha = np.full(alpha.shape, np.inf)
        idx = np.arange(alpha.size)

        add = (~active) & (theta > 0)
        sq = big_s[add] / big_q[add] ** 2
        gain[add] = 0.5 * ((big_q[add] ** 2 - big_s[add]) / big_s[add] + np.log(sq))
        new_alpha[add] = s[add] ** 2 / theta[add]

        reest = active & (theta > 0)
        a_new = s[reest] ** 2 / theta[reest]
        delta = 1.0 / a_new - 1.0 / alpha[reest]
        gain[reest] = 0.5 * (big_q[reest] ** 2 * delta / (big_s[reest] * delta + 1.0)
                             - np.log1p(big_s[reest] * delta))
        new_alpha[reest] = a_new

        delete = active & (theta <= 0)
        if active.sum() > 1:
            a_d = alpha[delete]
            gain[delete] = 0.5 * (big_q[delete] ** 2 / (big_s[delete] - a_d)
                                  - np.log1p(-big_s[delete] / a_d))
        best = int(idx[np.argmax(gain)])
        return best, gain[best], new_alpha[best]

    @staticmethod
    def _initial_basis(phi: np.ndarray, target: np.ndarray) -> int:
        """Basis most aligned with the targets (columns are unit norm)."""
        return int(np.argmax(np.abs(phi.T @ target)))

    def _finish(self, X, phi_scale, active, alpha, mu, sigma):
        """Undo the column scaling and store the fitted attributes."""
        scale = phi_scale[active]
        self.coef_ = mu / scale
        self.sigma_ = sigma / np.outer(scale, scale)
        self.alpha_ = alpha[active] * scale ** 2
        offset = 1 if self.fit_bias else 0
        self.bias_used_ = bool(self.fit_bias and active[0])
        self.relevance_ = np.flatnonzero(active[offset:])
        self.relevance_vectors_ = X[self.relevance_]
        self.n_features_in_ = X.shape[1]

    def _active_design(self, X: np.ndarray) -> np.ndarray:
        """Design matrix restricted to the bases kept in the model."""
        return self._design(X, self.relevance_vectors_, self.bias_used_)

    @staticmethod
    def _normalised(phi: np.ndarray):
        """Scale every column to unit norm; returns the scaled matrix and the norms."""
        norms = np.linalg.norm(phi, axis=0)
        norms[norms == 0] = 1.0
        return phi / norms, norms


class RelevanceVectorRegressor(RegressorMixin, _RVMBase):
    """Sparse Bayesian kernel regression (RVM for regression)."""

    def fit(self, X, y):
        """Fit by fast marginal likelihood maximisation, re-estimating the noise precision."""
        X, y = check_X_y(X, y, y_numeric=True)
        t = y.astype(float)
        phi, scale = self._normalised(self._design(X, X, self.fit_bias))
        n_samples, n_basis = phi.shape
        beta = 1.0 / max(0.1 * np.var(t), _EPS)
        alpha = np.full(n_basis, np.inf)
        active = np.zeros(n_basis, dtype=bool)
        first = self._initial_basis(phi, t)
        proj = (phi[:, first] @ t) ** 2
        active[first] = True
        alpha[first] = 1.0 / max(proj - 1.0 / beta, _EPS)
        for _ in range(self.max_iter):
            b = np.full(n_samples, beta)
            mu, sigma, big_s, big_q = self._statistics(phi, b, t, active, alpha)
            best, gain, a_new = self._best_action(alpha, active, big_s, big_q)
            if gain < self.tol:
                break
            alpha[best] = a_new
            active[best] = np.isfinite(a_new)
            # Re-estimate the noise precision with the updated model.
            mu, sigma, _, _ = self._statistics(phi, b, t, active, alpha)
            gamma = 1.0 - alpha[active] * np.diag(sigma)
            residual = t - phi[:, active] @ mu
            beta = max(n_samples - gamma.sum(), _EPS) / max(residual @ residual, _EPS)
        mu, sigma, _, _ = self._statistics(phi, np.full(n_samples, beta), t, active, alpha)
        self.beta_ = beta
        self._finish(X, scale, active, alpha, mu, sigma)
        return self

    def predict(self, X, return_std: bool = False):
        """Posterior mean prediction; with ``return_std`` also the predictive std."""
        check_is_fitted(self, "coef_")
        phi = self._active_design(check_array(X))
        mean = phi @ self.coef_
        if not return_std:
            return mean
        variance = 1.0 / self.beta_ + np.einsum("ij,jk,ik->i", phi, self.sigma_, phi)
        return mean, np.sqrt(variance)


class _BinaryRVC(ClassifierMixin, _RVMBase):
    """Binary RVM classifier with a Laplace-approximated posterior."""

    @staticmethod
    def _posterior_mode(phi_a, t, alpha_a, w):
        """Newton/IRLS search of the posterior mode, with step halving for safety."""
        def log_post(weights):
            z = phi_a @ weights
            return np.sum(t * z - np.logaddexp(0.0, z)) - 0.5 * np.sum(alpha_a * weights ** 2)

        current = log_post(w)
        for _ in range(50):
            y = _sigmoid(phi_a @ w)
            grad = phi_a.T @ (t - y) - alpha_a * w
            hessian = (phi_a.T * (y * (1.0 - y))) @ phi_a + np.diag(alpha_a)
            step = np.linalg.solve(hessian + _EPS * np.eye(len(w)), grad)
            for _ in range(20):
                candidate = log_post(w + step)
                if candidate >= current:
                    break
                step *= 0.5
            w, previous, current = w + step, current, candidate
            if abs(current - previous) < 1e-9 * (1.0 + abs(current)):
                break
        return w

    def fit(self, X, y):
        """Fit by alternating the Laplace posterior and fast marginal likelihood steps."""
        X, y = check_X_y(X, y)
        self.classes_ = unique_labels(y)
        if len(self.classes_) != 2:
            raise ValueError("_BinaryRVC needs exactly two classes")
        t = (y == self.classes_[1]).astype(float)
        phi, scale = self._normalised(self._design(X, X, self.fit_bias))
        n_basis = phi.shape[1]
        alpha = np.full(n_basis, np.inf)
        active = np.zeros(n_basis, dtype=bool)
        first = 0 if self.fit_bias else self._initial_basis(phi, 2.0 * t - 1.0)
        active[first] = True
        alpha[first] = 1.0
        w = np.zeros(n_basis)
        for _ in range(self.max_iter):
            w[~active] = 0.0
            w[active] = self._posterior_mode(phi[:, active], t, alpha[active], w[active])
            y_hat = _sigmoid(phi[:, active] @ w[active])
            b = np.maximum(y_hat * (1.0 - y_hat), _EPS)
            t_hat = phi[:, active] @ w[active] + (t - y_hat) / b
            _, _, big_s, big_q = self._statistics(phi, b, t_hat, active, alpha)
            best, gain, a_new = self._best_action(alpha, active, big_s, big_q)
            if gain < self.tol:
                break
            alpha[best] = a_new
            active[best] = np.isfinite(a_new)
        w[~active] = 0.0
        w[active] = self._posterior_mode(phi[:, active], t, alpha[active], w[active])
        y_hat = _sigmoid(phi[:, active] @ w[active])
        b = np.maximum(y_hat * (1.0 - y_hat), _EPS)
        pa = phi[:, active]
        sigma = np.linalg.inv((pa.T * b) @ pa + np.diag(alpha[active]))
        self._finish(X, scale, active, alpha, w[active], sigma)
        return self

    def decision_function(self, X):
        """Linear predictor (log-odds of the second class)."""
        check_is_fitted(self, "coef_")
        return self._active_design(check_array(X)) @ self.coef_

    def predict_proba(self, X):
        """Class probabilities with MacKay's moderated output (uses the posterior covariance)."""
        check_is_fitted(self, "coef_")
        phi = self._active_design(check_array(X))
        mean = phi @ self.coef_
        variance = np.einsum("ij,jk,ik->i", phi, self.sigma_, phi)
        p = _sigmoid(mean / np.sqrt(1.0 + np.pi * variance / 8.0))
        return np.column_stack([1.0 - p, p])

    def predict(self, X):
        """Most probable class label."""
        return self.classes_[(self.decision_function(X) > 0).astype(int)]


class RelevanceVectorClassifier(ClassifierMixin, _RVMBase):
    """Sparse Bayesian kernel classifier (RVM); one-vs-rest above two classes."""

    def fit(self, X, y):
        """Fit a binary RVC, or one per class when there are more than two."""
        X, y = check_X_y(X, y)
        self.classes_ = unique_labels(y)
        binary = _BinaryRVC(**self.get_params())
        if len(self.classes_) == 2:
            self.estimator_ = binary.fit(X, y)
        else:
            self.estimator_ = OneVsRestClassifier(binary).fit(X, y)
        self.n_features_in_ = X.shape[1]
        return self

    @property
    def relevance_(self) -> np.ndarray:
        """Training-sample indices of the relevance vectors (union over classes for one-vs-rest)."""
        check_is_fitted(self, "estimator_")
        if isinstance(self.estimator_, OneVsRestClassifier):
            return np.unique(np.concatenate([e.relevance_ for e in self.estimator_.estimators_]))
        return self.estimator_.relevance_

    def predict(self, X):
        """Predicted class labels."""
        check_is_fitted(self, "estimator_")
        return self.estimator_.predict(X)

    def predict_proba(self, X):
        """Class probabilities (normalised over classes for one-vs-rest)."""
        check_is_fitted(self, "estimator_")
        return self.estimator_.predict_proba(X)


def _sigmoid(z: np.ndarray) -> np.ndarray:
    """Numerically stable logistic function."""
    return 0.5 * (1.0 + np.tanh(0.5 * z))
