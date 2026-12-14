"""
fastai tabular learner with a scikit-learn interface.

``FastaiTabularClassifier`` wraps ``fastai.tabular`` (``TabularPandas`` +
``tabular_learner``) so a table of numeric columns can be fitted and queried
like any scikit-learn estimator. Inputs are 2-D arrays or DataFrames; all
columns are treated as continuous and normalised by fastai. CPU only.
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,invalid-name
# Estimators take hyper-parameters in the constructor; X, y follow scikit-learn.
from typing import Optional, Sequence

import numpy as np

from .._optional import require


class FastaiTabularClassifier:
    """Classifier on tabular data trained with fastai's ``fit_one_cycle``."""

    def __init__(self, layers: Sequence[int] = (64, 32), epochs: int = 20, lr: float = 1e-2,
                 batch_size: int = 64, seed: int = 0):
        self.layers = list(layers)
        self.epochs = epochs
        self.lr = lr
        self.batch_size = batch_size
        self.seed = seed
        self.classes_: Optional[np.ndarray] = None
        self._learn = None
        self._columns: list = []

    def get_params(self, deep: bool = True) -> dict:  # pylint: disable=unused-argument
        """Constructor parameters (scikit-learn convention)."""
        return {k: getattr(self, k) for k in ("layers", "epochs", "lr", "batch_size", "seed")}

    def set_params(self, **params) -> "FastaiTabularClassifier":
        """Set constructor parameters."""
        for key, value in params.items():
            setattr(self, key, value)
        return self

    def _frame(self, X):
        """DataFrame with the training column names."""
        import pandas as pd  # pylint: disable=import-outside-toplevel
        if isinstance(X, pd.DataFrame):
            return X.reset_index(drop=True)
        X = np.asarray(X, dtype=np.float32)
        return pd.DataFrame(X, columns=self._columns or [f"x{i}" for i in range(X.shape[1])])

    def fit(self, X, y) -> "FastaiTabularClassifier":
        """Train on ``X`` (N, F) and labels ``y``."""
        fastai = require("fastai.tabular.all", "fastai")
        torch = require("torch")
        torch.manual_seed(self.seed)
        self._columns = [str(c) for c in (X.columns if hasattr(X, "columns")
                                          else [f"x{i}" for i in range(np.asarray(X).shape[1])])]
        frame = self._frame(X)
        frame.columns = self._columns
        self.classes_, y_idx = np.unique(np.asarray(y), return_inverse=True)
        frame["_target"] = y_idx.astype(np.int64)
        splits = fastai.RandomSplitter(valid_pct=0.2, seed=self.seed)(range(len(frame)))
        tab = fastai.TabularPandas(frame, procs=[fastai.Normalize], cat_names=[],
                                   cont_names=self._columns, y_names="_target",
                                   y_block=fastai.CategoryBlock(), splits=splits)
        loaders = tab.dataloaders(bs=self.batch_size, device="cpu")
        self._learn = fastai.tabular_learner(loaders, layers=self.layers, metrics=fastai.accuracy)
        with self._learn.no_bar(), self._learn.no_logging():
            self._learn.fit_one_cycle(self.epochs, self.lr)
        return self

    def predict_proba(self, X) -> np.ndarray:
        """Class probabilities, columns in the order of ``classes_``."""
        if self._learn is None:
            raise RuntimeError("Model not trained")
        frame = self._frame(X)
        frame.columns = self._columns
        loader = self._learn.dls.test_dl(frame, bs=256)
        with self._learn.no_bar():
            probs, _ = self._learn.get_preds(dl=loader)
        return probs.numpy()

    def predict(self, X) -> np.ndarray:
        """Most probable class of every row."""
        return self.classes_[np.argmax(self.predict_proba(X), axis=1)]  # ty: ignore[not-subscriptable]  classes_ is None only before fit(); predict requires a fitted model

    def score(self, X, y) -> float:
        """Accuracy."""
        return float(np.mean(self.predict(X) == np.asarray(y)))
