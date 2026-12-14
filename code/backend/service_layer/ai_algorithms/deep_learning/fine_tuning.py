"""
Parameter-efficient fine-tuning of a pre-trained transformer with LoRA (peft).

``LoRATextClassifier`` puts a sequence-classification head on a Hugging Face
encoder (BERT, RoBERTa, MiniLM, ...) and trains it with LoRA (Hu et al. 2021):
the pre-trained weights stay frozen and low-rank update matrices of rank ``r``
are learned in the attention projections, so only a few percent of the
parameters are trained (``trainable_parameters`` reports how many). This is
fine-tuning in the transfer-learning sense: the model starts from what it
learned in pre-training (self-supervised masked language modelling).

The default model is multilingual (paraphrase-multilingual-MiniLM-L12-v2);
training runs a plain torch loop (AdamW), no ``Trainer``.
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,too-few-public-methods,invalid-name
# Estimators take hyper-parameters in the constructor; X, y, C follow scikit-learn.
from typing import Dict, List, Optional, Sequence

import numpy as np

from .._optional import require

DEFAULT_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


class LoRATextClassifier:
    """Text classifier fine-tuned with LoRA adapters."""

    def __init__(self, model: str = DEFAULT_MODEL, r: int = 8, lora_alpha: int = 16,
                 lora_dropout: float = 0.1, target_modules: Optional[List[str]] = None,
                 epochs: int = 10, lr: float = 2e-4, batch_size: int = 16, max_length: int = 128,
                 device: str = "cpu", seed: int = 0):
        self.model_name = model
        self.r = r
        self.lora_alpha = lora_alpha
        self.lora_dropout = lora_dropout
        self.target_modules = target_modules  # None: peft picks the default for the model
        self.epochs = epochs
        self.lr = lr
        self.batch_size = batch_size
        self.max_length = max_length
        self.device = device
        self.seed = seed
        self.classes_: Optional[np.ndarray] = None
        self.loss_history_: List[float] = []
        self._tokenizer = None
        self._model = None

    def fit(self, texts: Sequence[str], labels: Sequence) -> "LoRATextClassifier":
        """Fine-tune the LoRA adapters and the classification head."""
        torch = require("torch")
        transformers = require("transformers")
        peft = require("peft")
        torch.manual_seed(self.seed)
        self.classes_, y_idx = np.unique(np.asarray(labels), return_inverse=True)
        self._tokenizer = transformers.AutoTokenizer.from_pretrained(self.model_name)
        base = transformers.AutoModelForSequenceClassification.from_pretrained(
            self.model_name, num_labels=len(self.classes_))
        config = peft.LoraConfig(task_type=peft.TaskType.SEQ_CLS, r=self.r,
                                 lora_alpha=self.lora_alpha, lora_dropout=self.lora_dropout,
                                 target_modules=self.target_modules)
        self._model = peft.get_peft_model(base, config).to(self.device)
        optimizer = torch.optim.AdamW([p for p in self._model.parameters() if p.requires_grad],
                                      lr=self.lr)
        target = torch.from_numpy(y_idx.astype(np.int64))
        generator = torch.Generator().manual_seed(self.seed)
        texts = list(texts)
        self.loss_history_ = []
        for _ in range(self.epochs):
            self._model.train()
            order = torch.randperm(len(texts), generator=generator).tolist()
            total = 0.0
            for start in range(0, len(texts), self.batch_size):
                idx = order[start:start + self.batch_size]
                batch = self._encode([texts[i] for i in idx])
                optimizer.zero_grad()
                out = self._model(**batch, labels=target[idx].to(self.device))
                out.loss.backward()
                optimizer.step()
                total += out.loss.item() * len(idx)
            self.loss_history_.append(total / len(texts))
        return self

    def _encode(self, texts: Sequence[str]) -> Dict:
        """Tokenised batch on the model's device."""
        batch = self._tokenizer(list(texts), padding=True, truncation=True,  # ty: ignore[not-callable]  attribute is None only before _load()/fit(); set before this call
                                max_length=self.max_length, return_tensors="pt")
        return {k: v.to(self.device) for k, v in batch.items()}

    def trainable_parameters(self) -> Dict[str, float]:
        """Trainable and total parameter counts and their ratio."""
        if self._model is None:
            raise RuntimeError("Model not trained")
        trainable = sum(p.numel() for p in self._model.parameters() if p.requires_grad)
        total = sum(p.numel() for p in self._model.parameters())
        return {"trainable": trainable, "total": total, "ratio": trainable / total}

    def predict_proba(self, texts: Sequence[str]) -> np.ndarray:
        """Class probabilities, columns in the order of ``classes_``."""
        if self._model is None:
            raise RuntimeError("Model not trained")
        torch = require("torch")
        self._model.eval()
        texts = [texts] if isinstance(texts, str) else list(texts)
        with torch.no_grad():
            out = [torch.softmax(self._model(**self._encode(texts[i:i + 64])).logits, dim=1).cpu()
                   for i in range(0, len(texts), 64)]
        return torch.cat(out).numpy()

    def predict(self, texts: Sequence[str]) -> np.ndarray:
        """Most probable class of every text."""
        return self.classes_[np.argmax(self.predict_proba(texts), axis=1)]  # ty: ignore[not-subscriptable]  classes_ is None only before fit(); predict requires a fitted model

    def save(self, path: str) -> None:
        """Save only the LoRA adapter weights and the head (a few MB)."""
        if self._model is None:
            raise RuntimeError("Model not trained")
        self._model.save_pretrained(path)
