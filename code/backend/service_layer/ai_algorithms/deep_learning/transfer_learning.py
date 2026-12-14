"""
Transfer learning for images with a pre-trained timm backbone.

``TransferLearningClassifier`` reuses a network pre-trained on ImageNet
(default ``resnet18.a1_in1k``, about 45 MB, downloaded on first use):

- ``mode="features"`` (default): the backbone is frozen and used as a feature
  extractor; a logistic regression is trained on its pooled features. Fast, and
  works with tens of images per class.
- ``mode="fine_tune"``: a linear head is added and the network is trained end
  to end with a small learning rate (``train_backbone="last"`` unfreezes only the
  last stage, ``"all"`` everything). Needs more data and time.

Images are PIL images, file paths or arrays (H x W x 3, uint8); the backbone's
own preprocessing (resize, crop, normalisation) is applied.
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,too-few-public-methods,invalid-name
# Estimators take hyper-parameters in the constructor; X, y, C follow scikit-learn.
from typing import Any, List, Optional, Sequence

import numpy as np

from .._optional import require
from ..ocr.ocr import to_pil

DEFAULT_BACKBONE = "resnet18.a1_in1k"
MODES = ("features", "fine_tune")


class TransferLearningClassifier:
    """Image classifier on top of a pre-trained backbone."""

    def __init__(self, backbone: str = DEFAULT_BACKBONE, mode: str = "features",
                 train_backbone: str = "last", epochs: int = 5, lr: float = 1e-4,
                 batch_size: int = 16, C: float = 1.0, device: str = "cpu", seed: int = 0):
        if mode not in MODES:
            raise ValueError(f"Unknown mode: {mode}; known: {', '.join(MODES)}")
        self.backbone = backbone
        self.mode = mode
        self.train_backbone = train_backbone
        self.epochs = epochs
        self.lr = lr
        self.batch_size = batch_size
        self.C = C  # inverse regularisation of the head
        self.device = device
        self.seed = seed
        self.classes_: Optional[np.ndarray] = None
        self.loss_history_: List[float] = []
        self._model = None
        self._transform = None
        self._head = None

    def _load(self):
        """Backbone without its classifier, and its preprocessing transform."""
        if self._model is None:
            timm = require("timm")
            self._model = timm.create_model(self.backbone, pretrained=True,
                                            num_classes=0).to(self.device).eval()
            config = timm.data.resolve_data_config({}, model=self._model)
            self._transform = timm.data.create_transform(**config)
        return self._model

    def _tensor(self, images: Sequence[Any]):
        """Batch tensor of preprocessed images."""
        torch = require("torch")
        self._load()
        return torch.stack([self._transform(to_pil(img)) for img in images])  # ty: ignore[not-callable]  attribute is None only before _load()/fit(); set before this call

    def extract_features(self, images: Sequence[Any]) -> np.ndarray:
        """Pooled backbone features, one row per image."""
        torch = require("torch")
        model = self._load()
        model.eval()
        feats = []
        with torch.no_grad():
            for start in range(0, len(images), self.batch_size):
                batch = self._tensor(images[start:start + self.batch_size]).to(self.device)
                feats.append(model(batch).cpu().numpy())
        return np.concatenate(feats)

    def fit(self, images: Sequence[Any], y) -> "TransferLearningClassifier":
        """Train the head (``features``) or the whole network (``fine_tune``)."""
        self.classes_, y_idx = np.unique(np.asarray(y), return_inverse=True)
        if self.mode == "features":
            linear_model = require("sklearn.linear_model", "scikit-learn")
            self._head = linear_model.LogisticRegression(C=self.C, max_iter=2000)
            self._head.fit(self.extract_features(images), y_idx)
            return self
        self._fine_tune(list(images), y_idx)
        return self

    def _fine_tune(self, images: List[Any], y_idx: np.ndarray) -> None:
        """End-to-end training with a new linear head."""
        torch = require("torch")
        torch.manual_seed(self.seed)
        model = self._load()
        for param in model.parameters():
            param.requires_grad = self.train_backbone == "all"
        if self.train_backbone == "last":
            stages = [m for m in model.children() if any(True for _ in m.parameters())]
            for param in stages[-1].parameters():
                param.requires_grad = True
        self._head = torch.nn.Linear(model.num_features, len(self.classes_)).to(self.device)  # ty: ignore[invalid-argument-type]  declared Optional until fit()/construction sets it; narrowing is by runtime guard
        params = [p for p in model.parameters() if p.requires_grad] + list(self._head.parameters())
        optimizer = torch.optim.AdamW(params, lr=self.lr)
        loss_fn = torch.nn.CrossEntropyLoss()
        data = self._tensor(images)
        target = torch.from_numpy(y_idx.astype(np.int64))
        generator = torch.Generator().manual_seed(self.seed)
        self.loss_history_ = []
        for _ in range(self.epochs):
            model.train()
            order = torch.randperm(len(data), generator=generator)
            total = 0.0
            for start in range(0, len(data), self.batch_size):
                idx = order[start:start + self.batch_size]
                optimizer.zero_grad()
                logits = self._head(model(data[idx].to(self.device)))
                loss = loss_fn(logits, target[idx].to(self.device))
                loss.backward()
                optimizer.step()
                total += loss.item() * len(idx)
            self.loss_history_.append(total / len(data))
        model.eval()

    def predict_proba(self, images: Sequence[Any]) -> np.ndarray:
        """Class probabilities, columns in the order of ``classes_``."""
        if self._head is None:
            raise RuntimeError("Model not trained")
        if self.mode == "features":
            return self._head.predict_proba(self.extract_features(images))
        torch = require("torch")
        with torch.no_grad():
            logits = self._head(torch.from_numpy(self.extract_features(images)).to(self.device))
            return torch.softmax(logits, dim=1).cpu().numpy()

    def predict(self, images: Sequence[Any]) -> np.ndarray:
        """Most probable class of every image."""
        return self.classes_[np.argmax(self.predict_proba(images), axis=1)]  # ty: ignore[not-subscriptable]  classes_ is None only before fit(); predict requires a fitted model
