"""
AutoML behind one interface: ``AutoML(backend).fit(X, y, task, time_budget_s)``.

The backends search models within a time budget and return a leaderboard
(model, score, fit time) and the best model, which can ``predict``:

- ``sklearn``: baseline that is always available; cross-validates a few
  scikit-learn models one after another until the budget is used;
- ``flaml``: FLAML (``pip install flaml``);
- ``h2o``: H2O AutoML (``pip install h2o``, needs Java);
- ``mljar``: mljar-supervised (``pip install mljar-supervised``).

``autogluon.tabular``, ``pycaret`` and ``auto-sklearn`` do not install next to the
scikit-learn 1.8 / pandas 3 / Python 3.13 stack; they would need a venv of their
own, so there is no backend for them (see ``doc/AUTOML.md``).

Scores are comparable inside one leaderboard only: higher is better, accuracy
for ``classification`` and R^2 for ``regression`` where the backend reports it
(``h2o`` and ``mljar`` report the negated value of their own sort metric,
``metric`` in the result says which).
"""
# pylint: disable=invalid-name,too-many-instance-attributes,import-outside-toplevel
# pylint: disable=line-too-long,protected-access
# X / y follow the scikit-learn naming conventions; heavy libraries are imported
# inside the methods that need them.
import shutil
import tempfile
import time
from dataclasses import dataclass, field
from typing import Any, List, Optional

import numpy as np

from .._optional import installed, require

TASKS = ("classification", "regression")
# backend name -> importable module, in the order "auto" tries them
BACKEND_MODULES = {"flaml": "flaml", "mljar": "supervised", "h2o": "h2o", "sklearn": "sklearn"}


@dataclass
class LeaderboardEntry:
    """One model of the leaderboard: name, score (higher is better) and fit time in seconds."""
    model: str
    score: float
    fit_time_s: Optional[float] = None


@dataclass
class AutoMLResult:
    """Outcome of ``AutoML.fit``: leaderboard sorted best first, name of the best model, metric."""
    backend: str
    task: str
    metric: str
    leaderboard: List[LeaderboardEntry] = field(default_factory=list)
    best_model: str = ""
    total_time_s: float = 0.0


def available_backends() -> List[str]:
    """Backends whose library is installed (checked without importing it)."""
    return [name for name, module in BACKEND_MODULES.items() if installed(module)]


def _candidates(task: str) -> List[tuple]:
    """(name, estimator) pairs tried by the ``sklearn`` backend, cheapest first."""
    from sklearn.ensemble import (
        GradientBoostingClassifier, GradientBoostingRegressor,
        RandomForestClassifier, RandomForestRegressor,
    )
    from sklearn.linear_model import LogisticRegression, Ridge
    from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
    if task == "classification":
        return [
            ("logistic_regression", make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))),
            ("decision_tree", DecisionTreeClassifier(random_state=0)),
            ("knn", make_pipeline(StandardScaler(), KNeighborsClassifier())),
            ("random_forest", RandomForestClassifier(n_estimators=100, random_state=0)),
            ("gradient_boosting", GradientBoostingClassifier(random_state=0)),
        ]
    return [
        ("ridge", make_pipeline(StandardScaler(), Ridge())),
        ("decision_tree", DecisionTreeRegressor(random_state=0)),
        ("knn", make_pipeline(StandardScaler(), KNeighborsRegressor())),
        ("random_forest", RandomForestRegressor(n_estimators=100, random_state=0)),
        ("gradient_boosting", GradientBoostingRegressor(random_state=0)),
    ]


class AutoML:
    """Run an AutoML backend and keep its best model for ``predict``.

    ``backend`` is ``"auto"`` (first installed of flaml, mljar, h2o, sklearn) or one
    of ``BACKEND_MODULES``. A missing library raises ``ImportError`` naming the package.
    H2O keeps a local cluster alive after ``fit`` (``predict`` needs it); call
    ``shutdown()`` or use the object as a context manager.
    """

    def __init__(self, backend: str = "auto", random_state: int = 0, n_jobs: int = 2):
        """Choose the backend; nothing heavy is imported yet."""
        if backend == "auto":
            backend = available_backends()[0]
        if backend not in BACKEND_MODULES:
            raise ValueError(f"unknown backend {backend!r}, choose from {sorted(BACKEND_MODULES)}")
        self.backend = backend
        self.random_state = random_state
        self.n_jobs = n_jobs
        self.result: Optional[AutoMLResult] = None
        self.best_model_: Any = None
        self._task = ""
        self._h2o_columns: List[str] = []
        self._tmpdir: Optional[str] = None

    def __enter__(self) -> "AutoML":
        """Context manager entry."""
        return self

    def __exit__(self, *exc) -> None:
        """Context manager exit: release the backend (H2O cluster, temporary files)."""
        self.shutdown()

    def fit(self, X, y, task: str = "classification", time_budget_s: float = 30) -> AutoMLResult:
        """Search models for at most about ``time_budget_s`` seconds and return the result."""
        if task not in TASKS:
            raise ValueError(f"task must be one of {TASKS}, got {task!r}")
        X = np.asarray(X)
        y = np.asarray(y)
        if len(X) != len(y):
            raise ValueError("X and y have different lengths")
        require(BACKEND_MODULES[self.backend], {"mljar": "mljar-supervised"}.get(self.backend))
        self._task = task
        start = time.time()
        result = getattr(self, f"_fit_{self.backend}")(X, y, task, float(time_budget_s))
        result.leaderboard.sort(key=lambda e: e.score, reverse=True)
        result.total_time_s = time.time() - start
        self.result = result
        return result

    def predict(self, X) -> np.ndarray:
        """Predictions of the best model (class labels for classification)."""
        if self.best_model_ is None:
            raise RuntimeError("call fit() first")
        X = np.asarray(X)
        if self.backend == "h2o":
            import h2o
            frame = h2o.H2OFrame(X.tolist(), column_names=self._h2o_columns)
            return self.best_model_.predict(frame).as_data_frame(use_multi_thread=False)["predict"].to_numpy()
        return np.asarray(self.best_model_.predict(X))

    def shutdown(self) -> None:
        """Stop the H2O cluster and delete temporary files; harmless for other backends."""
        if self.backend == "h2o" and self.best_model_ is not None:
            import h2o
            h2o.cluster().shutdown(prompt=False)
        if self._tmpdir:
            shutil.rmtree(self._tmpdir, ignore_errors=True)
            self._tmpdir = None
        self.best_model_ = None

    # ---- backends ---------------------------------------------------------

    def _fit_sklearn(self, X, y, task, budget) -> AutoMLResult:
        """Cross-validate the baseline models until the budget is used; refit the best one."""
        from sklearn.base import clone
        from sklearn.model_selection import cross_val_score
        metric = "accuracy" if task == "classification" else "r2"
        result = AutoMLResult("sklearn", task, metric)
        start = time.time()
        fitted = {}
        for name, estimator in _candidates(task):
            if fitted and time.time() - start > budget:
                break
            t0 = time.time()
            score = float(np.mean(cross_val_score(estimator, X, y, cv=3, scoring=metric,
                                                  n_jobs=self.n_jobs)))
            fitted[name] = estimator
            result.leaderboard.append(LeaderboardEntry(name, score, time.time() - t0))
        best = max(result.leaderboard, key=lambda e: e.score)
        result.best_model = best.model
        self.best_model_ = clone(fitted[best.model]).fit(X, y)
        return result

    def _fit_flaml(self, X, y, task, budget) -> AutoMLResult:
        """FLAML: the leaderboard holds the best configuration found for each learner."""
        from flaml import AutoML as FlamlAutoML
        metric = "accuracy" if task == "classification" else "r2"
        automl = FlamlAutoML()
        automl.fit(X, y, task=task, time_budget=budget, metric=metric, seed=self.random_state,
                   n_jobs=self.n_jobs, verbose=0)
        result = AutoMLResult("flaml", task, metric, best_model=str(automl.best_estimator))
        for name, loss in automl.best_loss_per_estimator.items():
            if not np.isfinite(loss):
                continue  # this learner never finished within the budget
            state = getattr(automl, "_search_states", {}).get(name)
            seconds = getattr(state, "total_time_used", None)
            if name == automl.best_estimator:
                seconds = automl.best_config_train_time
            # loss is 1 - metric for both accuracy and r2
            result.leaderboard.append(LeaderboardEntry(name, float(1 - loss), seconds))
        self.best_model_ = automl
        return result

    def _fit_mljar(self, X, y, task, budget) -> AutoMLResult:
        """mljar-supervised in ``Explain`` mode; results go to a temporary directory."""
        from supervised import AutoML as MljarAutoML
        self._tmpdir = tempfile.mkdtemp(prefix="aip-mljar-")
        if task == "classification":
            kind = "binary_classification" if len(np.unique(y)) == 2 else "multiclass_classification"
        else:
            kind = "regression"
        automl = MljarAutoML(results_path=self._tmpdir, mode="Explain", ml_task=kind,
                             total_time_limit=max(int(budget), 10), random_state=self.random_state,
                             explain_level=0, n_jobs=self.n_jobs, verbose=0)
        automl.fit(X, y)
        board = automl.get_leaderboard()
        metric = str(board["metric_type"].iloc[0])
        result = AutoMLResult("mljar", task, f"-{metric}", best_model=str(automl._best_model.get_name()))
        for _, row in board.iterrows():
            result.leaderboard.append(LeaderboardEntry(str(row["name"]), -float(row["metric_value"]),
                                                       float(row["train_time"])))
        self.best_model_ = automl
        return result

    def _fit_h2o(self, X, y, task, budget) -> AutoMLResult:
        """H2O AutoML; the leaderboard is sorted by H2O's own metric, reported negated."""
        import h2o
        from h2o.automl import H2OAutoML
        h2o.init(nthreads=self.n_jobs, max_mem_size="2G", verbose=False)
        h2o.no_progress()
        self._h2o_columns = [f"x{i}" for i in range(X.shape[1])]
        frame = h2o.H2OFrame(X.tolist(), column_names=self._h2o_columns)
        frame["y"] = h2o.H2OFrame(y.reshape(-1, 1).tolist(), column_names=["y"])
        if task == "classification":
            frame["y"] = frame["y"].asfactor()
        aml = H2OAutoML(max_runtime_secs=max(int(budget), 10), seed=self.random_state,
                        include_algos=["GLM", "DRF", "GBM", "XGBoost"], nfolds=3)
        aml.train(x=self._h2o_columns, y="y", training_frame=frame)
        board = h2o.automl.get_leaderboard(aml, extra_columns="training_time_ms").as_data_frame()
        metric = board.columns[1]
        result = AutoMLResult("h2o", task, f"-{metric}", best_model=str(board["model_id"].iloc[0]))
        for _, row in board.iterrows():
            result.leaderboard.append(LeaderboardEntry(str(row["model_id"]), -float(row[metric]),
                                                       float(row["training_time_ms"]) / 1000))
        self.best_model_ = aml.leader
        return result
