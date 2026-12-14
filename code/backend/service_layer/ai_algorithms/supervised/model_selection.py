"""
Dataset splitting, cross-validation and hyper-parameter search - thin wrappers on scikit-learn.

- ``train_validation_test_split``: three-way split (train / validation / test),
  optionally stratified, reproducible with ``random_state``.
- ``cross_validation_splits``: index pairs of the usual CV schemes
  (k-fold, stratified, group, time series, shuffle, leave-one-out).
- ``cross_validate_model``: scores of an estimator over a CV scheme.
- ``grid_search``: exhaustive (``GridSearchCV``) or randomised
  (``RandomizedSearchCV``) hyper-parameter search;
- ``optuna_search``: Bayesian hyper-parameter search (Optuna, TPE sampler);
- ``smac_search``: Bayesian optimisation with SMAC3 (random forest surrogate), same
  interface and result as ``optuna_search`` (``pip install smac``; verified in ``.venv.ai-free``).
"""
# pylint: disable=invalid-name,too-many-positional-arguments,too-many-instance-attributes
# X / y follow the scikit-learn naming conventions.
import tempfile
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
from sklearn.model_selection import (
    GridSearchCV,
    GroupKFold,
    KFold,
    LeaveOneOut,
    RandomizedSearchCV,
    ShuffleSplit,
    StratifiedKFold,
    TimeSeriesSplit,
    cross_validate,
    train_test_split,
)

from .._optional import require

CV_METHODS = ("kfold", "stratified", "group", "timeseries", "shuffle", "loo")


@dataclass
class DataSplit:
    """Result of a train / validation / test split; validation parts are None when not requested."""
    X_train: np.ndarray
    X_test: np.ndarray
    y_train: Optional[np.ndarray] = None
    y_test: Optional[np.ndarray] = None
    X_val: Optional[np.ndarray] = None
    y_val: Optional[np.ndarray] = None


@dataclass
class CrossValidationResult:
    """Per-fold scores of every metric, with their mean and standard deviation."""
    scores: Dict[str, np.ndarray]
    mean: Dict[str, float] = field(default_factory=dict)
    std: Dict[str, float] = field(default_factory=dict)
    n_splits: int = 0


@dataclass
class GridSearchResult:
    """Outcome of a hyper-parameter search."""
    best_params: Dict[str, Any]
    best_score: float
    best_estimator: Any
    cv_results: Dict[str, Any]


def train_validation_test_split(X, y=None, test_size: float = 0.2,
                                validation_size: float = 0.0, stratify: bool = False,
                                shuffle: bool = True,
                                random_state: Optional[int] = None) -> DataSplit:
    """Split into train, validation and test parts.

    ``test_size`` and ``validation_size`` are fractions of the WHOLE dataset, so
    ``test_size=0.2, validation_size=0.1`` gives 70 / 10 / 20. ``validation_size=0``
    gives a plain train/test split. ``stratify`` keeps the class proportions of ``y``
    in every part (classification only).
    """
    if not 0.0 < test_size < 1.0:
        raise ValueError("test_size must be in (0, 1)")
    if not 0.0 <= validation_size < 1.0 or test_size + validation_size >= 1.0:
        raise ValueError("validation_size must be in [0, 1) and test_size + validation_size < 1")
    if stratify and y is None:
        raise ValueError("stratify needs y")
    arrays = [X] if y is None else [X, y]
    parts = train_test_split(*arrays, test_size=test_size, shuffle=shuffle,
                             stratify=y if stratify else None, random_state=random_state)
    if y is None:
        X_rest, X_test = parts
        y_rest = y_test = None
    else:
        X_rest, X_test, y_rest, y_test = parts
    if validation_size == 0.0:
        return DataSplit(X_train=X_rest, X_test=X_test, y_train=y_rest, y_test=y_test)
    # The validation fraction is relative to what is left after removing the test part.
    relative = validation_size / (1.0 - test_size)
    arrays = [X_rest] if y_rest is None else [X_rest, y_rest]
    parts = train_test_split(*arrays, test_size=relative, shuffle=shuffle,
                             stratify=y_rest if stratify else None, random_state=random_state)
    if y_rest is None:
        X_train, X_val = parts
        y_train = y_val = None
    else:
        X_train, X_val, y_train, y_val = parts
    return DataSplit(X_train=X_train, X_test=X_test, y_train=y_train, y_test=y_test,
                     X_val=X_val, y_val=y_val)


def make_cv(method: str = "kfold", n_splits: int = 5, shuffle: bool = True,
            random_state: Optional[int] = None, test_size: float = 0.2):
    """Return the scikit-learn splitter object for a CV scheme named in ``CV_METHODS``."""
    if method == "kfold":
        return KFold(n_splits=n_splits, shuffle=shuffle,
                     random_state=random_state if shuffle else None)
    if method == "stratified":
        return StratifiedKFold(n_splits=n_splits, shuffle=shuffle,
                               random_state=random_state if shuffle else None)
    if method == "group":
        return GroupKFold(n_splits=n_splits)
    if method == "timeseries":
        # Time order must be kept: never shuffled, every test fold is after its train fold.
        return TimeSeriesSplit(n_splits=n_splits)
    if method == "shuffle":
        return ShuffleSplit(n_splits=n_splits, test_size=test_size, random_state=random_state)
    if method == "loo":
        return LeaveOneOut()
    raise ValueError(f"Unknown cross-validation method: {method}; known: {', '.join(CV_METHODS)}")


def cross_validation_splits(X, y=None, method: str = "kfold", n_splits: int = 5,
                            groups: Optional[Sequence] = None, shuffle: bool = True,
                            random_state: Optional[int] = None,
                            test_size: float = 0.2) -> List[Tuple[np.ndarray, np.ndarray]]:
    """List of ``(train_indices, test_indices)`` pairs for the chosen CV scheme."""
    if method == "stratified" and y is None:
        raise ValueError("stratified cross-validation needs y")
    if method == "group" and groups is None:
        raise ValueError("group cross-validation needs groups")
    splitter = make_cv(method, n_splits, shuffle, random_state, test_size)
    return list(splitter.split(X, y, groups))


def cross_validate_model(estimator, X, y, method: str = "kfold", n_splits: int = 5,
                         scoring: Union[str, Sequence[str], None] = None,
                         groups: Optional[Sequence] = None, shuffle: bool = True,
                         random_state: Optional[int] = None,
                         n_jobs: Optional[int] = None) -> CrossValidationResult:
    """Score ``estimator`` over the folds of a CV scheme.

    ``scoring`` is a scikit-learn scorer name or a list of them; ``None`` uses the
    estimator's own ``score`` (accuracy for classifiers, R^2 for regressors).
    """
    cv = make_cv(method, n_splits, shuffle, random_state)
    raw = cross_validate(estimator, X, y, cv=cv, scoring=scoring, groups=groups, n_jobs=n_jobs)
    scores = {key[len("test_"):]: np.asarray(val) for key, val in raw.items()
              if key.startswith("test_")}
    return CrossValidationResult(
        scores=scores,
        mean={k: float(np.mean(v)) for k, v in scores.items()},
        std={k: float(np.std(v)) for k, v in scores.items()},
        n_splits=len(next(iter(scores.values()))),
    )


def grid_search(estimator, param_grid: Dict[str, Any], X, y, method: str = "kfold",
                n_splits: int = 5, scoring: Optional[str] = None, randomized: bool = False,
                n_iter: int = 10, shuffle: bool = True, random_state: Optional[int] = None,
                n_jobs: Optional[int] = None) -> GridSearchResult:
    """Hyper-parameter search with cross-validation; refits the best model on all data.

    With ``randomized=True`` ``param_grid`` may hold distributions (e.g. from
    ``scipy.stats``) and ``n_iter`` candidates are sampled instead of trying all.
    """
    cv = make_cv(method, n_splits, shuffle, random_state)
    if randomized:
        search = RandomizedSearchCV(estimator, param_grid, n_iter=n_iter, cv=cv, scoring=scoring,
                                    random_state=random_state, n_jobs=n_jobs)
    else:
        search = GridSearchCV(estimator, param_grid, cv=cv, scoring=scoring, n_jobs=n_jobs)
    search.fit(X, y)
    return GridSearchResult(best_params=search.best_params_, best_score=float(search.best_score_),
                            best_estimator=search.best_estimator_, cv_results=search.cv_results_)


def optuna_search(estimator, param_space: Dict[str, Any], X, y, n_trials: int = 30,
                  method: str = "kfold", n_splits: int = 5, scoring: Optional[str] = None,
                  shuffle: bool = True, random_state: Optional[int] = None,
                  timeout: Optional[float] = None) -> GridSearchResult:
    """Bayesian hyper-parameter search with Optuna (TPE sampler), scored by cross-validation.

    ``param_space`` maps a parameter name to a spec:
    ``("int", low, high)``, ``("float", low, high)``, ``("log", low, high)`` (float on a
    log scale) or a list of choices. The best estimator is refitted on all data.
    ``cv_results`` holds the trials (``params`` and ``scores``).
    """
    optuna = require("optuna")
    base = require("sklearn.base", "scikit-learn")
    cv = make_cv(method, n_splits, shuffle, random_state)

    def suggest(trial, name, spec):
        if isinstance(spec, (list, tuple)) and spec and spec[0] in ("int", "float", "log"):
            kind, low, high = spec
            if kind == "int":
                return trial.suggest_int(name, int(low), int(high))
            return trial.suggest_float(name, float(low), float(high), log=kind == "log")
        return trial.suggest_categorical(name, list(spec))

    def objective(trial):
        params = {name: suggest(trial, name, spec) for name, spec in param_space.items()}
        model = base.clone(estimator).set_params(**params)
        return float(np.mean(cross_validate(model, X, y, cv=cv, scoring=scoring)["test_score"]))

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    study = optuna.create_study(direction="maximize",
                                sampler=optuna.samplers.TPESampler(seed=random_state))
    study.optimize(objective, n_trials=n_trials, timeout=timeout)
    best = base.clone(estimator).set_params(**study.best_params).fit(X, y)
    trials = [t for t in study.trials if t.value is not None]
    return GridSearchResult(best_params=dict(study.best_params), best_score=float(study.best_value),
                            best_estimator=best,
                            cv_results={"params": [t.params for t in trials],
                                        "scores": [t.value for t in trials]})


def smac_search(estimator, param_space: Dict[str, Any], X, y, n_trials: int = 30,
                method: str = "kfold", n_splits: int = 5, scoring: Optional[str] = None,
                shuffle: bool = True, random_state: Optional[int] = None,
                timeout: Optional[float] = None) -> GridSearchResult:
    """Hyper-parameter search with SMAC3, same interface as ``optuna_search``.

    Uses ``HyperparameterOptimizationFacade`` (random forest surrogate).

    ``param_space`` has the same specs as for ``optuna_search``; ``n_trials`` and ``timeout``
    (seconds) bound the search, whichever comes first. The best estimator is refitted on all data.
    SMAC minimises, so the cross-validated score is negated inside and reported un-negated.
    """
    require("smac")
    base = require("sklearn.base", "scikit-learn")
    from ConfigSpace import (  # pylint: disable=import-outside-toplevel,import-error
        Categorical, ConfigurationSpace, Float, Integer)
    # pylint: disable-next=import-outside-toplevel,import-error
    from smac import HyperparameterOptimizationFacade, Scenario
    cv = make_cv(method, n_splits, shuffle, random_state)
    seed = 0 if random_state is None else int(random_state)
    space = ConfigurationSpace(seed=seed)
    for name, spec in param_space.items():
        if isinstance(spec, (list, tuple)) and spec and spec[0] in ("int", "float", "log"):
            kind, low, high = spec
            if kind == "int":
                space.add(Integer(name, (int(low), int(high))))
            else:
                space.add(Float(name, (float(low), float(high)), log=kind == "log"))
        else:
            space.add(Categorical(name, list(spec)))
    seen: List[Tuple[Dict[str, Any], float]] = []

    def objective(config, seed: int = 0) -> float:  # pylint: disable=unused-argument
        params = dict(config)
        model = base.clone(estimator).set_params(**params)
        score = float(np.mean(cross_validate(model, X, y, cv=cv, scoring=scoring)["test_score"]))
        seen.append((params, score))
        return -score

    scenario = Scenario(space, deterministic=True, n_trials=n_trials, seed=seed,
                        walltime_limit=timeout if timeout else float("inf"),
                        output_directory=tempfile.mkdtemp(prefix="aip-smac-"))
    smac = HyperparameterOptimizationFacade(scenario, objective, overwrite=True, logging_level=40)
    incumbent = smac.optimize()
    best_params = dict(incumbent)
    best_score = max(score for params, score in seen if params == best_params)
    best = base.clone(estimator).set_params(**best_params).fit(X, y)
    return GridSearchResult(best_params=best_params, best_score=best_score, best_estimator=best,
                            cv_results={"params": [p for p, _ in seen],
                                        "scores": [s for _, s in seen]})
