"""
CLIP (image + text multimodality) via ``transformers``.

``CLIPEncoder`` embeds images and texts into one space, so that
- ``classify`` does zero-shot image classification: the label whose prompt
  (``"a photo of a {label}"``) is closest to the image wins, no training;
- ``search`` ranks images for a text query (image search by text).

Images can be PIL images, file paths or arrays (H, W, 3). The default model is
``openai/clip-vit-base-patch32`` (~600 MB, downloaded on first use).
"""
# pylint: disable=too-few-public-methods
from dataclasses import dataclass
from typing import List, Sequence

import numpy as np

from .._optional import require

DEFAULT_MODEL = "openai/clip-vit-base-patch32"


@dataclass
class CLIPClassification:
    """Zero-shot result: best label and probabilities per image (columns follow ``labels``)."""
    labels: List[str]
    predictions: List[str]
    probabilities: np.ndarray


@dataclass
class CLIPSearchHit:
    """One image of a search result: index in the given list and cosine similarity."""
    index: int
    score: float


class CLIPEncoder:
    """Zero-shot image classification and text-to-image search with CLIP."""

    def __init__(self, model_name: str = DEFAULT_MODEL, device: str = "cpu"):
        self.model_name = model_name
        self.device = device
        self._model = None
        self._processor = None

    def _load(self):
        """Load model and processor on first use."""
        if self._model is None:
            transformers = require("transformers")
            self._processor = transformers.CLIPProcessor.from_pretrained(self.model_name)
            self._model = transformers.CLIPModel.from_pretrained(self.model_name)
            self._model.to(self.device).eval()

    @staticmethod
    def _as_images(images: Sequence):
        """Convert paths and arrays to RGB PIL images."""
        pil = require("PIL.Image", "pillow")
        out = []
        for item in images:
            if isinstance(item, str):
                item = pil.open(item)
            elif isinstance(item, np.ndarray):
                item = pil.fromarray(item.astype(np.uint8))
            out.append(item.convert("RGB"))
        return out

    def encode_images(self, images: Sequence) -> np.ndarray:
        """L2-normalised image embeddings (N, D)."""
        torch = require("torch")
        self._load()
        inputs = self._processor(images=self._as_images(images), return_tensors="pt")  # ty: ignore[not-callable]  attribute is None only before _load()/fit(); set before this call
        with torch.no_grad():
            vectors = self._model.get_image_features(  # ty: ignore[missing-union-attribute]  attribute is None only before _load()/fit(); set before this call
                pixel_values=inputs["pixel_values"].to(self.device))
        # newer transformers return an output object
        vectors = getattr(vectors, "pooler_output", vectors)
        vectors = vectors / vectors.norm(dim=-1, keepdim=True)
        return vectors.cpu().numpy()

    def encode_texts(self, texts: Sequence[str]) -> np.ndarray:
        """L2-normalised text embeddings (N, D)."""
        torch = require("torch")
        self._load()
        inputs = self._processor(text=list(texts), return_tensors="pt", padding=True,  # ty: ignore[not-callable]  attribute is None only before _load()/fit(); set before this call
                                 truncation=True)
        with torch.no_grad():
            vectors = self._model.get_text_features(  # ty: ignore[missing-union-attribute]  attribute is None only before _load()/fit(); set before this call
                input_ids=inputs["input_ids"].to(self.device),
                attention_mask=inputs["attention_mask"].to(self.device))
        vectors = getattr(vectors, "pooler_output", vectors)
        vectors = vectors / vectors.norm(dim=-1, keepdim=True)
        return vectors.cpu().numpy()

    def classify(self, images: Sequence, labels: Sequence[str],
                 template: str = "a photo of a {}") -> CLIPClassification:
        """Zero-shot classification of ``images`` into ``labels`` (softmax of scaled cosines)."""
        self._load()
        scale = float(self._model.logit_scale.detach().exp())  # ty: ignore[missing-union-attribute]  attribute is None only before _load()/fit(); set before this call
        prompts = [template.format(label) for label in labels]
        logits = scale * self.encode_images(images) @ self.encode_texts(prompts).T
        logits -= logits.max(axis=1, keepdims=True)
        probs = np.exp(logits)
        probs /= probs.sum(axis=1, keepdims=True)
        return CLIPClassification(list(labels), [labels[i] for i in probs.argmax(axis=1)], probs)

    def search(self, query: str, images: Sequence, top_k: int = 5) -> List[CLIPSearchHit]:
        """Images ranked by cosine similarity to the text ``query`` (best first)."""
        scores = self.encode_images(images) @ self.encode_texts([query])[0]
        order = np.argsort(-scores)[:top_k]
        return [CLIPSearchHit(int(i), float(scores[i])) for i in order]
