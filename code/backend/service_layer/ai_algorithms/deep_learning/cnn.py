"""
Convolutional neural network classifier (own, torch) with a scikit-learn interface.

``CNNClassifier`` stacks ``Conv2d -> BatchNorm -> ReLU -> MaxPool`` blocks (one
per entry of ``channels``), global average pooling and a linear layer, and is
trained with Adam and cross-entropy. Inputs are images as an array of shape
(N, H, W) for one channel or (N, C, H, W); pixel values are standardised with
the training mean and std. ``fit`` / ``predict`` / ``predict_proba`` / ``score``
behave like scikit-learn's, so the model works with ``model_selection``.
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,too-few-public-methods,invalid-name
# Estimators take hyper-parameters in the constructor; X, y, C follow scikit-learn.
from typing import Optional, Sequence

import numpy as np

from .._optional import require


class CNNClassifier:
    """Small CNN for image classification."""

    def __init__(self, channels: Sequence[int] = (16, 32), kernel_size: int = 3,
                 dropout: float = 0.2, epochs: int = 20, batch_size: int = 64, lr: float = 1e-3,
                 weight_decay: float = 0.0, device: str = "cpu", seed: int = 0,
                 verbose: bool = False):
        self.channels = tuple(channels)
        self.kernel_size = kernel_size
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
        return {k: getattr(self, k) for k in ("channels", "kernel_size", "dropout", "epochs",
                                              "batch_size", "lr", "weight_decay", "device",
                                              "seed", "verbose")}

    def set_params(self, **params) -> "CNNClassifier":
        """Set constructor parameters."""
        for key, value in params.items():
            setattr(self, key, value)
        return self

    @staticmethod
    def _as_nchw(X) -> np.ndarray:
        """(N, H, W) -> (N, 1, H, W); (N, C, H, W) unchanged."""
        X = np.asarray(X, dtype=np.float32)
        if X.ndim == 3:
            X = X[:, None]
        if X.ndim != 4:
            raise ValueError("images must have shape (N, H, W) or (N, C, H, W)")
        return X

    def _build(self, torch, in_channels: int, n_classes: int):
        """Conv blocks, global average pooling, dropout and the classifier."""
        nn = torch.nn
        layers, previous = [], in_channels
        for width in self.channels:
            layers += [nn.Conv2d(previous, width, self.kernel_size, padding=self.kernel_size // 2),
                       nn.BatchNorm2d(width), nn.ReLU(), nn.MaxPool2d(2, ceil_mode=True)]
            previous = width
        layers += [nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(self.dropout),
                   nn.Linear(previous, n_classes)]
        return nn.Sequential(*layers).to(self.device)

    def fit(self, X, y) -> "CNNClassifier":
        """Train on images ``X`` and labels ``y``."""
        torch = require("torch")
        torch.manual_seed(self.seed)
        X = self._as_nchw(X)
        self.classes_, y_idx = np.unique(np.asarray(y), return_inverse=True)
        self._mean, self._std = float(X.mean()), float(X.std() + 1e-8)
        data = torch.from_numpy((X - self._mean) / self._std)
        target = torch.from_numpy(y_idx.astype(np.int64))
        self._net = self._build(torch, X.shape[1], len(self.classes_))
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
                loss = loss_fn(self._net(data[idx].to(self.device)), target[idx].to(self.device))
                loss.backward()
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
        data = torch.from_numpy((self._as_nchw(X) - self._mean) / self._std)
        self._net.eval()
        with torch.no_grad():
            out = [torch.softmax(self._net(data[i:i + 256].to(self.device)), dim=1).cpu()
                   for i in range(0, len(data), 256)]
        return torch.cat(out).numpy()

    def predict(self, X) -> np.ndarray:
        """Most probable class of every image."""
        return self.classes_[np.argmax(self.predict_proba(X), axis=1)]

    def score(self, X, y) -> float:
        """Accuracy."""
        return float(np.mean(self.predict(X) == np.asarray(y)))
