"""
Recurrent sequence classifier (own, torch) with a scikit-learn interface.

``RNNClassifier`` runs an ``nn.RNN``, ``nn.GRU`` or ``nn.LSTM`` (``cell``) over
a sequence and classifies from the last hidden state of the last layer, like
``CNNClassifier`` does for images. Inputs are arrays of shape (N, T) for a
univariate sequence or (N, T, F); features are standardised with the training
mean and std. Sequences of unequal length can be given as a list of 1-D / 2-D
arrays: they are padded with zeros and packed, so padding does not reach the
hidden state. ``fit`` / ``predict`` / ``predict_proba`` / ``score`` behave like
scikit-learn's, so the model works with ``model_selection``.
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,too-few-public-methods,invalid-name
# Estimators take hyper-parameters in the constructor; X, y follow scikit-learn.
from typing import Optional

import numpy as np

from .._optional import require

CELLS = ("rnn", "gru", "lstm")


class RNNClassifier:
    """RNN / GRU / LSTM sequence classifier."""

    def __init__(self, cell: str = "gru", hidden: int = 32, layers: int = 1,
                 dropout: float = 0.0, epochs: int = 30, batch_size: int = 64, lr: float = 5e-3,
                 weight_decay: float = 0.0, device: str = "cpu", seed: int = 0,
                 verbose: bool = False):
        if cell not in CELLS:
            raise ValueError(f"cell must be one of {CELLS}")
        self.cell = cell
        self.hidden = hidden
        self.layers = layers
        self.dropout = dropout
        self.epochs = epochs
        self.batch_size = batch_size
        self.lr = lr
        self.weight_decay = weight_decay
        self.device = device
        self.seed = seed
        self.verbose = verbose
        self.classes_: Optional[np.ndarray] = None
        self.loss_history_ = []
        self._net = None
        self._mean = 0.0
        self._std = 1.0

    def get_params(self, deep: bool = True) -> dict:  # pylint: disable=unused-argument
        """Constructor parameters (scikit-learn convention, enables clone / grid search)."""
        return {k: getattr(self, k) for k in ("cell", "hidden", "layers", "dropout", "epochs",
                                              "batch_size", "lr", "weight_decay", "device",
                                              "seed", "verbose")}

    def set_params(self, **params) -> "RNNClassifier":
        """Set constructor parameters."""
        for key, value in params.items():
            setattr(self, key, value)
        return self

    @staticmethod
    def _prepare(X):
        """Return (padded float32 array (N, T, F), lengths (N,))."""
        if isinstance(X, np.ndarray) and X.dtype != object:
            items = list(X)
        else:
            items = [np.asarray(item) for item in X]
        items = [np.asarray(item, dtype=np.float32) for item in items]
        items = [item[:, None] if item.ndim == 1 else item for item in items]
        if any(item.ndim != 2 or item.shape[1] != items[0].shape[1] for item in items):
            raise ValueError("sequences must have shape (T,) or (T, F) with one common F")
        lengths = np.array([len(item) for item in items])
        padded = np.zeros((len(items), lengths.max(), items[0].shape[1]), dtype=np.float32)
        for i, item in enumerate(items):
            padded[i, :len(item)] = item
        return padded, lengths

    def _build(self, torch, n_features: int, n_classes: int):
        """Recurrent stack plus a linear classifier on the last hidden state."""
        nn = torch.nn

        class _Net(nn.Module):
            """Recurrent layers and the output layer."""

            def __init__(self, cell, hidden, layers, dropout):
                super().__init__()
                rnn_cls = {"rnn": nn.RNN, "gru": nn.GRU, "lstm": nn.LSTM}[cell]
                self.rnn = rnn_cls(n_features, hidden, num_layers=layers, batch_first=True,
                                   dropout=dropout if layers > 1 else 0.0)
                self.out = nn.Linear(hidden, n_classes)

            def forward(self, x, lengths):  # pylint: disable=arguments-differ
                """Logits for a padded batch; padding is skipped through packing."""
                packed = nn.utils.rnn.pack_padded_sequence(x, lengths.cpu(), batch_first=True,
                                                           enforce_sorted=False)
                _, state = self.rnn(packed)
                last = (state[0] if isinstance(state, tuple) else state)[-1]
                return self.out(last)

        return _Net(self.cell, self.hidden, self.layers, self.dropout).to(self.device)

    def fit(self, X, y) -> "RNNClassifier":
        """Train on sequences ``X`` and labels ``y``."""
        torch = require("torch")
        torch.manual_seed(self.seed)
        padded, lengths = self._prepare(X)
        self.classes_, y_idx = np.unique(np.asarray(y), return_inverse=True)
        mask = np.arange(padded.shape[1])[None, :] < lengths[:, None]
        self._mean, self._std = float(padded[mask].mean()), float(padded[mask].std() + 1e-8)
        data = torch.from_numpy((padded - self._mean) / self._std * mask[..., None])
        lens = torch.from_numpy(lengths)
        target = torch.from_numpy(y_idx.astype(np.int64))
        self._net = self._build(torch, padded.shape[2], len(self.classes_))
        optimizer = torch.optim.Adam(self._net.parameters(), lr=self.lr,
                                     weight_decay=self.weight_decay)
        loss_fn = torch.nn.CrossEntropyLoss()
        generator = torch.Generator().manual_seed(self.seed)
        self.loss_history_ = []
        for epoch in range(self.epochs):
            self._net.train()
            order = torch.randperm(len(data), generator=generator)
            total = 0.0
            for start in range(0, len(data), self.batch_size):
                idx = order[start:start + self.batch_size]
                optimizer.zero_grad()
                logits = self._net(data[idx].to(self.device), lens[idx])
                loss = loss_fn(logits, target[idx].to(self.device))
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self._net.parameters(), 5.0)
                optimizer.step()
                total += loss.item() * len(idx)
            self.loss_history_.append(total / len(data))
            if self.verbose:
                print(f"epoch {epoch + 1}/{self.epochs} loss {self.loss_history_[-1]:.4f}")
        return self

    def predict_proba(self, X) -> np.ndarray:
        """Class probabilities, columns in the order of ``classes_``."""
        if self._net is None:
            raise RuntimeError("Model not trained")
        torch = require("torch")
        padded, lengths = self._prepare(X)
        mask = np.arange(padded.shape[1])[None, :] < lengths[:, None]
        data = torch.from_numpy((padded - self._mean) / self._std * mask[..., None])
        lens = torch.from_numpy(lengths)
        self._net.eval()
        with torch.no_grad():
            out = [torch.softmax(self._net(data[i:i + 256].to(self.device), lens[i:i + 256]),
                                 dim=1).cpu() for i in range(0, len(data), 256)]
        return torch.cat(out).numpy()

    def predict(self, X) -> np.ndarray:
        """Most probable class of every sequence."""
        return self.classes_[np.argmax(self.predict_proba(X), axis=1)]  # ty: ignore[not-subscriptable]  classes_ is None only before fit(); predict requires a fitted model

    def score(self, X, y) -> float:
        """Accuracy."""
        return float(np.mean(self.predict(X) == np.asarray(y)))
