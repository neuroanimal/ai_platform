"""
AutoML behind one interface: ``AutoML(backend).fit(X, y, task, time_budget_s)``.

The backends search models within a time budget and return a leaderboard
(model, score, fit time) and the best model, which can ``predict``:

- ``sklearn``: baseline that is always available; cross-validates a few
  scikit-learn models one after another until the budget is used;
- ``flaml``: FLAML (``pip install flaml``);
- ``h2o``: H2O AutoML (``pip install h2o``, needs Java);
- ``mljar``: mljar-supervised (``pip install mljar-supervised``).

- ``autogluon``: AutoGluon Tabular (``autogluon.tabular``);
- ``pycaret``: PyCaret ``compare_models`` (``pycaret``);
- ``autosklearn``: auto-sklearn (``auto-sklearn``);
- ``tabpfn``: TabPFN v2 (``tabpfn``), a pretrained transformer for small tables (n <= 10 000 rows);
  no search, one fit; the leaderboard has the one model, scored by 3-fold cross-validation.
  The v2 checkpoints (29 MB classifier, 44 MB regressor, Apache licence, no login) are fetched from
  Hugging Face once; the v2.5 and later ones are gated. Verified in ``~/repo/.venv.ai-free``.

``autogluon.tabular``, ``pycaret`` and ``auto-sklearn`` do not install next to the
scikit-learn / pandas 3 / Python 3.13 stack of ``.venv.ai313``; they are used from
independent venvs (see ``PYTHON_VERSIONS.md``):

- ``autogluon``: ``~/repo/.venv.ai-free`` (Python 3.13), run 2026-12-13;
- ``pycaret``: ``~/repo/.venv.ai311`` (Python 3.11, PyCaret 3.3.2), run for classification
  and regression on 2026-12-14 (``test_py311_venv_live.py``);
- ``autosklearn``: ``~/repo/.venv.ai39`` (Python 3.9, auto-sklearn 0.15.0, scikit-learn 0.24.2).
  It does not install on 3.11 (no scikit-learn 0.24 wheel); the calling script needs an
  ``if __name__ == "__main__"`` guard.

Scores are comparable inside one leaderboard only: higher is better, accuracy
for ``classification`` and R^2 for ``regression`` where the backend reports it
(``h2o`` and ``mljar`` report the negated value of their own sort metric,
``metric`` in the result says which).
"""
# pylint: disable=invalid-name,too-many-instance-attributes,import-outside-toplevel
# pylint: disable=line-too-long,protected-access,import-error,too-few-public-methods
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
BACKEND_MODULES = {"flaml": "flaml", "mljar": "supervised", "h2o": "h2o",
                   "autogluon": "autogluon.tabular", "pycaret": "pycaret",
                   "autosklearn": "autosklearn", "tabpfn": "tabpfn", "sklearn": "sklearn"}
# backend name -> pip package, where it differs from the module name
TABPFN_MAX_ROWS = 10_000  # TabPFN v2 is trained for tables up to about this size
BACKEND_PACKAGES = {"mljar": "mljar-supervised", "autogluon": "autogluon.tabular",
                    "autosklearn": "auto-sklearn"}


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

    ``backend`` is ``"auto"`` (first installed of flaml, mljar, h2o, autogluon, pycaret, autosklearn, sklearn) or one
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
        self._h2o_server = None  # H2OLocalServer started by fit, stopped by shutdown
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
        require(BACKEND_MODULES[self.backend], BACKEND_PACKAGES.get(self.backend))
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
        server = self._h2o_server
        if self.backend == "h2o" and server is not None:
            import h2o
            try:
                h2o.cluster().shutdown(prompt=False)
            except Exception:  # pylint: disable=broad-exception-caught  # cluster may be gone already
                pass
            server.shutdown()  # kills the JVM process H2O launched, if still running
            self._h2o_server = None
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
        result = AutoMLResult("mljar", task, f"-{metric}", best_model=str(automl._best_model.get_name()))  # ty: ignore[missing-union-attribute]  attribute is None only before _load()/fit(); set before this call
        for _, row in board.iterrows():
            result.leaderboard.append(LeaderboardEntry(str(row["name"]), -float(row["metric_value"]),
                                                       float(row["train_time"])))
        self.best_model_ = automl
        return result

    def _fit_h2o(self, X, y, task, budget) -> AutoMLResult:
        """H2O AutoML; the leaderboard is sorted by H2O's own metric, reported negated."""
        import h2o
        from h2o.automl import H2OAutoML
        # A free port of our own: the default 54321 attaches to any cluster that is
        # already there (e.g. an orphan of a killed run), and a wedged one hangs fit.
        import socket
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        h2o.init(ip="127.0.0.1", port=port, nthreads=self.n_jobs, max_mem_size="2G",
                 verbose=False)
        # Remember the JVM we started: shutdown() must stop it even when fit fails,
        # and `cluster().shutdown()` alone left a JVM behind per run (nine were found
        # alive on 2026-12-17, about 3 GB of RAM).
        self._h2o_server = getattr(h2o.connection(), "local_server", None)
        h2o.no_progress()
        self._h2o_columns = [f"x{i}" for i in range(X.shape[1])]
        frame = h2o.H2OFrame(X.tolist(), column_names=self._h2o_columns)
        frame["y"] = h2o.H2OFrame(y.reshape(-1, 1).tolist(), column_names=["y"])
        if task == "classification":
            frame["y"] = frame["y"].asfactor()
        aml = H2OAutoML(max_runtime_secs=max(int(budget), 10), seed=self.random_state,
                        include_algos=["GLM", "DRF", "GBM", "XGBoost"], nfolds=3)
        aml.train(x=self._h2o_columns, y="y", training_frame=frame)
        board = h2o.automl.get_leaderboard(aml, extra_columns="training_time_ms").as_data_frame()  # ty: ignore[possibly-missing-submodule]  imported by the optional library itself
        metric = board.columns[1]
        result = AutoMLResult("h2o", task, f"-{metric}", best_model=str(board["model_id"].iloc[0]))
        for _, row in board.iterrows():
            result.leaderboard.append(LeaderboardEntry(str(row["model_id"]), -float(row[metric]),
                                                       float(row["training_time_ms"]) / 1000))
        self.best_model_ = aml.leader
        return result

    def _fit_autogluon(self, X, y, task, budget) -> AutoMLResult:
        """AutoGluon Tabular; the leaderboard is its validation score (accuracy or R^2)."""
        import pandas as pd
        from autogluon.tabular import TabularPredictor  # ty: ignore[import-not-found]  optional library, installed only in .venv.ai311; imported lazily
        metric = "accuracy" if task == "classification" else "r2"
        self._tmpdir = tempfile.mkdtemp(prefix="aip-autogluon-")
        frame = pd.DataFrame(X, columns=[f"x{i}" for i in range(X.shape[1])])
        frame["y"] = y
        predictor = TabularPredictor(
            label="y", eval_metric=metric, path=self._tmpdir, verbosity=0,
            problem_type="regression" if task == "regression" else None,
        ).fit(frame, time_limit=max(int(budget), 10), presets="medium_quality")
        board = predictor.leaderboard(silent=True)
        result = AutoMLResult("autogluon", task, metric, best_model=str(predictor.model_best))
        for _, row in board.iterrows():
            result.leaderboard.append(LeaderboardEntry(str(row["model"]), float(row["score_val"]),
                                                       float(row["fit_time"])))
        self.best_model_ = _FrameModel(predictor, X.shape[1])
        return result

    def _fit_pycaret(self, X, y, task, budget) -> AutoMLResult:
        """PyCaret ``compare_models`` within ``budget`` (verified in ``.venv.ai311``)."""
        import pandas as pd
        frame = pd.DataFrame(X, columns=[f"x{i}" for i in range(X.shape[1])])
        frame["y"] = y
        if task == "classification":
            from pycaret import classification as module  # ty: ignore[import-not-found]  optional library, installed only in .venv.ai311; imported lazily
            metric, column = "accuracy", "Accuracy"
        else:
            from pycaret import regression as module  # ty: ignore[import-not-found]  optional library, installed only in .venv.ai311; imported lazily
            metric, column = "r2", "R2"
        module.setup(frame, target="y", session_id=self.random_state, verbose=False,
                     n_jobs=self.n_jobs)
        best = module.compare_models(budget_time=max(budget / 60, 0.2), verbose=False)
        board = module.pull()
        result = AutoMLResult("pycaret", task, metric, best_model=str(board.index[0]))
        for _, row in board.iterrows():
            result.leaderboard.append(LeaderboardEntry(str(row["Model"]), float(row[column]),
                                                       float(row["TT (Sec)"])))
        self.best_model_ = best
        return result

    def _fit_tabpfn(self, X, y, task, budget) -> AutoMLResult:  # pylint: disable=unused-argument
        """TabPFN v2: no search (``budget`` is not used), refuses more than ``TABPFN_MAX_ROWS`` rows."""
        from sklearn.model_selection import cross_val_score
        from tabpfn import TabPFNClassifier, TabPFNRegressor  # ty: ignore[import-not-found]  optional library, installed only in .venv.ai-free; imported lazily
        from tabpfn.constants import ModelVersion  # ty: ignore[import-not-found]  same optional library
        if len(X) > TABPFN_MAX_ROWS:
            raise ValueError(f"tabpfn backend is for small tables (n <= {TABPFN_MAX_ROWS}), got {len(X)}")
        metric = "accuracy" if task == "classification" else "r2"
        cls = TabPFNClassifier if task == "classification" else TabPFNRegressor
        # v2: the newer checkpoints are gated and need a licence acceptance in a browser
        model = cls.create_default_for_version(ModelVersion.V2, device="cpu",
                                               random_state=self.random_state)
        t0 = time.time()
        score = float(np.mean(cross_val_score(model, X, y, cv=3, scoring=metric)))
        result = AutoMLResult("tabpfn", task, metric, best_model="tabpfn-v2")
        result.leaderboard.append(LeaderboardEntry("tabpfn-v2", score, time.time() - t0))
        self.best_model_ = model.fit(X, y)
        return result

    def _fit_autosklearn(self, X, y, task, budget) -> AutoMLResult:
        """auto-sklearn 0.15 (verified in ``~/repo/.venv.ai39``, Python 3.9; call it under ``if __name__ == \"__main__\"``, dask spawns processes)."""
        import autosklearn.classification  # ty: ignore[import-not-found]  optional library, installed only in .venv.ai311; imported lazily
        import autosklearn.regression  # ty: ignore[import-not-found]  optional library, installed only in .venv.ai311; imported lazily
        cls = (autosklearn.classification.AutoSklearnClassifier if task == "classification"
               else autosklearn.regression.AutoSklearnRegressor)
        automl = cls(time_left_for_this_task=max(int(budget), 30), seed=self.random_state,
                     n_jobs=self.n_jobs, memory_limit=3072)  # None fails in auto-sklearn 0.15 (assert memory_limit > 0)
        automl.fit(X, y)
        board = automl.leaderboard()
        metric = "accuracy" if task == "classification" else "r2"
        result = AutoMLResult("autosklearn", task, metric, best_model=str(board.index[0]))
        for name, row in board.iterrows():
            # leaderboard cost is 1 - metric for accuracy; R^2 reported as the negated cost
            result.leaderboard.append(LeaderboardEntry(str(name), float(1 - row["cost"]),
                                                       float(row.get("duration", 0.0))))
        self.best_model_ = automl
        return result


class _FrameModel:
    """Adapts a predictor that wants a DataFrame (AutoGluon) to ``predict(ndarray)``."""

    def __init__(self, predictor, n_columns: int):
        """Keep the predictor and the column names it was trained with."""
        self.predictor = predictor
        self.columns = [f"x{i}" for i in range(n_columns)]

    def predict(self, X) -> np.ndarray:
        """Predict for an array with the training column order."""
        import pandas as pd
        return self.predictor.predict(pd.DataFrame(np.asarray(X), columns=self.columns)).to_numpy()
