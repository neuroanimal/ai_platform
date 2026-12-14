"""
Zero-shot text classification: assign labels the classifier was never trained on.

Two methods:

- ``embedding`` (default): texts and label descriptions are embedded with a
  sentence-transformers model and compared by cosine similarity. Fast and
  multilingual with the default model (paraphrase-multilingual-MiniLM-L12-v2).
  The label text itself is compared by default (template ``"{}"``).
- ``nli``: the Hugging Face ``zero-shot-classification`` pipeline - every label
  becomes a hypothesis ("This text is about {label}.") scored by a natural
  language inference model; slower but usually more accurate. The default model
  is multilingual (MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli); being small,
  it is weaker on Polish than on English - pass a larger NLI model for Polish.
  Measured 2026-12-14 on 20 Polish sentences and 4 labels: the default 16/20 (0.8 s),
  ``MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7`` 20/20 (26 s, 558 MB) -
  recommended for Polish when accuracy matters (doc/report/benchmarks/2026-12-14/).

Models are downloaded from the Hugging Face Hub on first use and cached.
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,too-few-public-methods,invalid-name
# Estimators take hyper-parameters in the constructor; X, y, C follow scikit-learn.
from dataclasses import dataclass
from typing import List, Optional, Sequence

import numpy as np

from .._optional import require

DEFAULT_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEFAULT_NLI_MODEL = "MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli"
METHODS = ("embedding", "nli")


@dataclass
class ZeroShotResult:
    """Labels of one text, best first, with their scores."""
    text: str
    labels: List[str]
    scores: List[float]

    @property
    def label(self) -> str:
        """The best label."""
        return self.labels[0]


class ZeroShotClassifier:
    """Zero-shot classification by embedding similarity or by NLI."""

    def __init__(self, method: str = "embedding", model: Optional[str] = None,
                 hypothesis_template: Optional[str] = None, temperature: float = 0.05,
                 device: Optional[str] = None):
        if method not in METHODS:
            raise ValueError(f"Unknown zero-shot method: {method}; known: {', '.join(METHODS)}")
        self.method = method
        self.model_name = model or (DEFAULT_EMBEDDING_MODEL if method == "embedding"
                                    else DEFAULT_NLI_MODEL)
        # The embedding method compares the label itself by default: an English
        # template around a Polish label ("This text is about ekonomia.") pulled
        # Polish texts towards the wrong label in a check on 2026-12-12.
        self.hypothesis_template = hypothesis_template or (
            "{}" if method == "embedding" else "This text is about {}.")
        self.temperature = temperature  # softmax temperature of the embedding method
        self.device = device
        self._model = None

    def _load(self):
        """Load the model on first use."""
        if self._model is None:
            if self.method == "embedding":
                st = require("sentence_transformers", "sentence-transformers")
                self._model = st.SentenceTransformer(self.model_name, device=self.device)
            else:
                transformers = require("transformers")
                self._model = transformers.pipeline("zero-shot-classification",
                                                    model=self.model_name,
                                                    device=self.device or -1)
        return self._model

    def classify(self, texts: Sequence[str], labels: Sequence[str],
                 multi_label: bool = False) -> List[ZeroShotResult]:
        """Score every label for every text.

        Single-label scores sum to 1 over the labels; with ``multi_label`` each
        label is scored on its own in [0, 1].
        """
        if not labels:
            raise ValueError("at least one label is required")
        texts = [texts] if isinstance(texts, str) else list(texts)
        if self.method == "nli":
            return self._classify_nli(texts, list(labels), multi_label)
        return self._classify_embedding(texts, list(labels), multi_label)

    def _classify_embedding(self, texts, labels, multi_label):
        """Cosine similarity of text and label-description embeddings."""
        model = self._load()
        descriptions = [self.hypothesis_template.format(label) for label in labels]
        text_emb = model.encode(texts, normalize_embeddings=True)
        label_emb = model.encode(descriptions, normalize_embeddings=True)
        sims = np.asarray(text_emb) @ np.asarray(label_emb).T
        if multi_label:
            scores = (sims + 1.0) / 2.0
        else:
            logits = sims / self.temperature
            logits -= logits.max(axis=1, keepdims=True)
            scores = np.exp(logits) / np.exp(logits).sum(axis=1, keepdims=True)
        results = []
        for text, row in zip(texts, scores):
            order = np.argsort(-row)
            results.append(ZeroShotResult(text, [labels[i] for i in order],
                                          [float(row[i]) for i in order]))
        return results

    def _classify_nli(self, texts, labels, multi_label):
        """Hugging Face zero-shot-classification pipeline."""
        pipe = self._load()
        outputs = pipe(texts, candidate_labels=labels, multi_label=multi_label,
                       hypothesis_template=self.hypothesis_template)
        outputs = [outputs] if isinstance(outputs, dict) else outputs
        return [ZeroShotResult(o["sequence"], list(o["labels"]), [float(s) for s in o["scores"]])
                for o in outputs]
