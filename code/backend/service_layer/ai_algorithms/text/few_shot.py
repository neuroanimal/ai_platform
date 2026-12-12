"""
Few-shot text classification: learn classes from a handful of examples each.

Two methods:

- ``prototype`` (default, own implementation): every class is represented by
  the mean of the sentence embeddings of its examples (the idea of prototypical
  networks, Snell et al. 2017); a text gets the class of the nearest prototype
  by cosine similarity. No training beyond averaging, works from 1 example.
- ``setfit``: SetFit (Tunstall et al. 2022) - the sentence-transformers model
  is fine-tuned contrastively on pairs built from the examples, then a logistic
  regression head is trained on its embeddings. Better with 8+ examples per class.

The default model is multilingual (paraphrase-multilingual-MiniLM-L12-v2).
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,too-few-public-methods,invalid-name
# Estimators take hyper-parameters in the constructor; X, y, C follow scikit-learn.
from typing import List, Optional, Sequence

import numpy as np

from .._optional import require

DEFAULT_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
METHODS = ("prototype", "setfit")


class FewShotClassifier:
    """Few-shot classifier with ``fit`` / ``predict`` / ``predict_proba``."""

    def __init__(self, method: str = "prototype", model: Optional[str] = None,
                 temperature: float = 0.05, num_iterations: int = 20, num_epochs: int = 1,
                 batch_size: int = 16, random_state: int = 0, device: Optional[str] = None):
        if method not in METHODS:
            raise ValueError(f"Unknown few-shot method: {method}; known: {', '.join(METHODS)}")
        self.method = method
        self.model_name = model or DEFAULT_MODEL
        self.temperature = temperature
        self.num_iterations = num_iterations  # SetFit: contrastive pairs per example
        self.num_epochs = num_epochs
        self.batch_size = batch_size
        self.random_state = random_state
        self.device = device
        self.classes_: List = []
        self._encoder = None
        self._prototypes = None
        self._setfit = None

    def fit(self, texts: Sequence[str], labels: Sequence) -> "FewShotClassifier":
        """Learn the classes from the examples."""
        if len(texts) != len(labels) or not texts:
            raise ValueError("texts and labels must be non-empty and of equal length")
        self.classes_ = sorted(set(labels), key=str)
        if self.method == "setfit":
            self._fit_setfit(list(texts), list(labels))
        else:
            self._fit_prototypes(list(texts), list(labels))
        return self

    def _encode(self, texts: Sequence[str]) -> np.ndarray:
        """Normalised sentence embeddings."""
        if self._encoder is None:
            st = require("sentence_transformers", "sentence-transformers")
            self._encoder = st.SentenceTransformer(self.model_name, device=self.device)
        return np.asarray(self._encoder.encode(list(texts), normalize_embeddings=True))

    def _fit_prototypes(self, texts, labels) -> None:
        """One normalised mean embedding per class."""
        emb = self._encode(texts)
        labels = np.asarray(labels, dtype=object)
        protos = np.stack([emb[labels == c].mean(axis=0) for c in self.classes_])
        self._prototypes = protos / np.linalg.norm(protos, axis=1, keepdims=True)

    def _fit_setfit(self, texts, labels) -> None:
        """Contrastive fine-tuning plus a classification head (SetFit)."""
        setfit = require("setfit")
        datasets = require("datasets")
        tempfile = require("tempfile")
        train = datasets.Dataset.from_dict({"text": texts, "label": labels})
        model = setfit.SetFitModel.from_pretrained(self.model_name, labels=self.classes_)
        # output_dir in a temporary directory: SetFit's default ("checkpoints") is
        # relative to the working directory and left a folder in the repository.
        with tempfile.TemporaryDirectory() as output_dir:
            args = setfit.TrainingArguments(output_dir=output_dir, batch_size=self.batch_size,
                                            num_epochs=self.num_epochs,
                                            num_iterations=self.num_iterations,
                                            seed=self.random_state, report_to="none")
            trainer = setfit.Trainer(model=model, args=args, train_dataset=train)
            trainer.train()
        self._setfit = model

    def predict_proba(self, texts: Sequence[str]) -> np.ndarray:
        """Class probabilities, columns in the order of ``classes_``."""
        texts = [texts] if isinstance(texts, str) else list(texts)
        if self.method == "setfit":
            if self._setfit is None:
                raise RuntimeError("Model not trained")
            proba = np.asarray(self._setfit.predict_proba(texts))
            return proba
        if self._prototypes is None:
            raise RuntimeError("Model not trained")
        logits = self._encode(texts) @ self._prototypes.T / self.temperature
        logits -= logits.max(axis=1, keepdims=True)
        return np.exp(logits) / np.exp(logits).sum(axis=1, keepdims=True)

    def predict(self, texts: Sequence[str]) -> List:
        """Most probable class of every text."""
        return [self.classes_[i] for i in np.argmax(self.predict_proba(texts), axis=1)]
