"""
Convolutional neural network classifier (own, torch) with a scikit-learn interface.

``CNNClassifier`` stacks ``Conv2d -> BatchNorm -> ReLU -> MaxPool`` blocks (one
per entry of ``channels``), global average pooling and a linear layer, and is
trained with Adam and cross-entropy. Inputs are images as an array of shape
(N, H, W) for one channel or (N, C, H, W); pixel values are standardised with
the training mean and std. ``fit`` / ``predict`` / ``predict_proba`` / ``score``
behave like scikit-learn's, so the model works with ``model_selection``.

``trainer="torch"`` (default) is the plain loop; ``trainer="lightning"`` trains the same
network as a LightningModule with a CPU ``lightning.Trainer`` (no progress bar, no logger,
no checkpoints).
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
                 verbose: bool = False, trainer: str = "torch"):
        if trainer not in ("torch", "lightning"):
            raise ValueError("trainer must be 'torch' or 'lightning'")
        self.trainer = trainer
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
                                              "seed", "verbose", "trainer")}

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

    def _fit_lightning(self, torch, data, target) -> None:
        """Train ``self._net`` with a LightningModule on CPU (``trainer="lightning"``)."""
        lightning = require("lightning")
        net, lr, wd = self._net, self.lr, self.weight_decay
        history = self.loss_history_

        class _Module(lightning.LightningModule):
            """The same network and loss as the plain loop, wrapped for Lightning."""

            def __init__(self):
                super().__init__()
                self.net = net
                self.loss_fn = torch.nn.CrossEntropyLoss()

            def training_step(self, batch, batch_idx):  # pylint: disable=arguments-differ,unused-argument
                """Cross-entropy of one batch."""
                inputs, labels = batch
                return self.loss_fn(self.net(inputs), labels)

            def on_train_epoch_end(self):
                """Record the mean epoch loss, like ``loss_history_`` of the torch loop."""
                history.append(float(self.trainer.callback_metrics["loss"]))

            def configure_optimizers(self):
                """Adam, as in the plain loop."""
                return torch.optim.Adam(self.parameters(), lr=lr, weight_decay=wd)

        generator = torch.Generator().manual_seed(self.seed)
        loader = torch.utils.data.DataLoader(
            torch.utils.data.TensorDataset(data, target), batch_size=self.batch_size,
            shuffle=True, generator=generator)
        lightning.seed_everything(self.seed, verbose=False)
        trainer = lightning.Trainer(
            max_epochs=self.epochs, accelerator="cpu", enable_progress_bar=False,
            enable_model_summary=False, enable_checkpointing=False, logger=False,
            log_every_n_steps=1)
        module = _Module()
        # the epoch-end loss comes from self.log, so wrap training_step to log it
        original = module.training_step

        def logged_step(batch, batch_idx):
            loss = original(batch, batch_idx)
            module.log("loss", loss, on_step=False, on_epoch=True, prog_bar=False)
            return loss

        module.training_step = logged_step
        trainer.fit(module, loader)
        self._net = module.net.to(self.device)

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
        self.loss_history_ = []
        if self.trainer == "lightning":
            self._fit_lightning(torch, data, target)
            return self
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
        return self.classes_[np.argmax(self.predict_proba(X), axis=1)]  # ty: ignore[not-subscriptable]  classes_ is None only before fit(); predict requires a fitted model

    def score(self, X, y) -> float:
        """Accuracy."""
        return float(np.mean(self.predict(X) == np.asarray(y)))
