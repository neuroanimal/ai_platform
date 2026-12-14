"""
Zero-shot text classification: assign labels the classifier was never trained on.

Three methods:

- ``embedding`` (default): texts and label descriptions are embedded with a
  sentence-transformers model and compared by cosine similarity. Fast and
  multilingual with the default model (paraphrase-multilingual-MiniLM-L12-v2).
  The label text itself is compared by default (template ``"{}"``).
- ``nli``: the Hugging Face ``zero-shot-classification`` pipeline - every label
  becomes a hypothesis ("This text is about {label}.") scored by a natural
  language inference model; slower but usually more accurate. The default model
  is ``MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7`` (multilingual,
  558 MB). Measured 2026-12-14 on 20 Polish sentences and 4 labels: the earlier
  default ``MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli`` 16/20 (0.8 s), mDeBERTa
  20/20 (26 s) (doc/report/benchmarks/2026-12-14/). The small model is still
  available by passing ``model=DEFAULT_SMALL_NLI_MODEL``.
  ``backend="onnx"`` runs the same model as ONNX with int8 dynamic quantization
  (exported with ``torch.onnx.export`` and quantized with ``onnxruntime``; the
  files are cached under ``~/.cache/aip_onnx``). ``backend="onnx-fp32"`` runs the
  unquantized export: it gives the same scores as torch (differences about 1e-5) and
  is about 10 times faster on CPU here, while int8 loses accuracy on this model
  (DeBERTa is sensitive to it; see doc/report/benchmarks/2026-12-14/). **Recommended NLI
  backend: ``onnx-fp32``** (20/20, 0.15 s per sentence against torch 1.63 s; 1.1 GB cache). ``onnx`` (int8,
  338 MB) is the fast, small and slightly less accurate choice (19/20, flat scores: mean top score 0.41
  against 0.95); night run 50 tried per-channel dynamic (18/20), MatMul-only (15 and 18/20) and static QDQ
  with calibration (11/20 and 7/20): none beat the default int8 (doc/report/benchmarks/2026-12-14/zero_shot_quantization.md). ``optimum`` cannot be used for
  the export in this environment: the CFG Back-End pins optimum 2.3.0, which no
  longer contains ``optimum.onnxruntime`` (that moved to ``optimum-onnx``, which
  needs optimum 2.1).
- ``llm``: any ai_platform LLM adapter (default: Ollama ``qwen3:4b-instruct``).
  The labels are given as lettered options and the answer is limited to one
  token; the score of a label is the softmax of the log-probabilities of the
  option letters in that token (adapters that return no log-probabilities give
  1.0 for the chosen label and 0.0 for the others). Multi-label asks one
  yes/no question per label.

Models are downloaded from the Hugging Face Hub on first use and cached.
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,too-few-public-methods,invalid-name
# Estimators take hyper-parameters in the constructor; X, y, C follow scikit-learn.
import string
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence

import numpy as np

from .._optional import require

DEFAULT_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEFAULT_NLI_MODEL = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
DEFAULT_SMALL_NLI_MODEL = "MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli"
DEFAULT_LLM_MODEL = "qwen3:4b-instruct"
METHODS = ("embedding", "nli", "llm")
BACKENDS = ("torch", "onnx", "onnx-fp32")
ONNX_CACHE = Path.home() / ".cache" / "aip_onnx"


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
    """Zero-shot classification by embedding similarity, by NLI or by an LLM."""

    def __init__(self, method: str = "embedding", model: Optional[str] = None,
                 hypothesis_template: Optional[str] = None, temperature: float = 0.05,
                 device: Optional[str] = None, backend: str = "torch", llm=None):
        if method not in METHODS:
            raise ValueError(f"Unknown zero-shot method: {method}; known: {', '.join(METHODS)}")
        if backend not in BACKENDS:
            raise ValueError(f"Unknown backend: {backend}; known: {', '.join(BACKENDS)}")
        if backend != "torch" and method != "nli":
            raise ValueError(f"backend={backend!r} is available for method='nli' only")
        self.method = method
        self.backend = backend
        #: LLM adapter of method "llm" (initialized ai_platform adapter); None = Ollama.
        self.llm = llm
        self.model_name = model or {"embedding": DEFAULT_EMBEDDING_MODEL, "nli": DEFAULT_NLI_MODEL,
                                    "llm": DEFAULT_LLM_MODEL}[method]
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
            if self.method == "llm":
                self._model = self._load_llm()
            elif self.method == "nli" and self.backend != "torch":
                self._model = self._load_onnx()
            elif self.method == "embedding":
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
        if self.method == "llm":
            return self._classify_llm(texts, list(labels), multi_label)
        if self.method == "nli" and self.backend != "torch":
            return self._classify_onnx(texts, list(labels), multi_label)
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

    # ------------------------------------------------------------------
    # NLI through ONNX (int8)
    # ------------------------------------------------------------------

    def onnx_path(self) -> Path:
        """Where the ONNX file of the NLI model is cached (int8 or fp32 by the backend)."""
        name = "model_fp32.onnx" if self.backend == "onnx-fp32" else "model_int8.onnx"
        return ONNX_CACHE / self.model_name.replace("/", "--") / name

    def _export_onnx(self, target: Path) -> None:
        """Export the NLI model with torch; for the int8 backend quantize it (dynamic, int8)."""
        torch = require("torch")
        transformers = require("transformers")
        quant = require("onnxruntime.quantization", "onnxruntime")
        tokenizer = transformers.AutoTokenizer.from_pretrained(self.model_name)
        model = transformers.AutoModelForSequenceClassification.from_pretrained(
            self.model_name, dtype=torch.float32).eval()  # the Hub weights may be float16
        enc = tokenizer(["a b"], ["c d"], return_tensors="pt")
        target.parent.mkdir(parents=True, exist_ok=True)
        full = target if self.backend == "onnx-fp32" else target.with_name("model_fp32.onnx")
        axes = {"input_ids": {0: "batch", 1: "seq"}, "attention_mask": {0: "batch", 1: "seq"},
                "logits": {0: "batch"}}
        torch.onnx.export(model, (enc["input_ids"], enc["attention_mask"]), str(full),
                          input_names=["input_ids", "attention_mask"], output_names=["logits"],
                          dynamic_axes=axes, opset_version=17, dynamo=False)
        if self.backend == "onnx":
            quant.quantize_dynamic(str(full), str(target), weight_type=quant.QuantType.QInt8)
            full.unlink()  # the fp32 copy is only an intermediate (558 MB)

    def _load_onnx(self):
        """ONNX session, tokenizer and the logit indices of entailment and contradiction."""
        transformers = require("transformers")
        ort = require("onnxruntime")
        target = self.onnx_path()
        if not target.exists():
            self._export_onnx(target)
        config = transformers.AutoConfig.from_pretrained(self.model_name)
        ids = {name.lower(): idx for name, idx in config.label2id.items()}
        entail = next(i for n, i in ids.items() if n.startswith("entail"))
        contra = next(i for n, i in ids.items() if n.startswith("contra"))
        session = ort.InferenceSession(str(target), providers=["CPUExecutionProvider"])
        tokenizer = transformers.AutoTokenizer.from_pretrained(self.model_name)
        return session, tokenizer, entail, contra

    def _classify_onnx(self, texts, labels, multi_label):
        """Same scoring as the Hugging Face pipeline, with the int8 ONNX model."""
        session, tokenizer, entail, contra = self._load()
        results = []
        for text in texts:
            hypotheses = [self.hypothesis_template.format(label) for label in labels]
            enc = tokenizer([text] * len(labels), hypotheses, return_tensors="np",
                            padding=True, truncation=True)
            logits = session.run(["logits"], {"input_ids": enc["input_ids"].astype(np.int64),
                                              "attention_mask": enc["attention_mask"].astype(np.int64)})[0]
            if multi_label:
                pair = logits[:, [contra, entail]]
                pair = np.exp(pair - pair.max(axis=1, keepdims=True))
                scores = (pair / pair.sum(axis=1, keepdims=True))[:, 1]
            else:
                ent = logits[:, entail]
                scores = np.exp(ent - ent.max())
                scores = scores / scores.sum()
            order = np.argsort(-scores)
            results.append(ZeroShotResult(text, [labels[i] for i in order],
                                          [float(scores[i]) for i in order]))
        return results

    # ------------------------------------------------------------------
    # LLM
    # ------------------------------------------------------------------

    def _load_llm(self):
        """The LLM adapter: the one passed in, else Ollama with ``model_name``."""
        if self.llm is not None:
            return self.llm
        from ai_platform.common.llm.ollama_adapter import OllamaAdapter  # pylint: disable=import-outside-toplevel
        adapter = OllamaAdapter()
        adapter.initialize({"model": self.model_name})
        return adapter

    @staticmethod
    def _first_token_scores(result, letters):
        """Softmax over the log-probabilities of ``letters`` in the first answer token.

        None when the adapter returned no log-probabilities.
        """
        try:
            top = result.raw["choices"][0]["logprobs"]["content"][0]["top_logprobs"]
        except (KeyError, IndexError, TypeError):
            return None
        best = {}
        for entry in top:
            token = str(entry.get("token", "")).strip().upper()
            if token in letters:
                best[token] = max(best.get(token, -1e9), float(entry["logprob"]))
        if not best:
            return None
        values = np.array([best.get(letter, -1e9) for letter in letters])
        values = np.exp(values - values.max())
        return values / values.sum()

    def _ask_letter(self, adapter, question, letters):
        """One constrained question: scores of ``letters`` (log-probabilities or 1.0/0.0)."""
        result = adapter.chat_completion(
            [{"role": "user", "content": question}], max_tokens=4, temperature=0,
            logprobs=True, top_logprobs=20, allow_empty=True)
        scores = self._first_token_scores(result, letters)
        if scores is not None:
            return scores
        answer = result.text.strip().upper()
        chosen = next((i for i, letter in enumerate(letters) if answer.startswith(letter)), 0)
        scores = np.zeros(len(letters))
        scores[chosen] = 1.0
        return scores

    def _classify_llm(self, texts, labels, multi_label):
        """Zero-shot through an LLM, constrained to the label set."""
        adapter = self._load()
        if len(labels) > len(string.ascii_uppercase) - 1:
            raise ValueError("method='llm' supports at most 25 labels")
        letters = list(string.ascii_uppercase[:len(labels)])
        results = []
        for text in texts:
            if multi_label:
                scores = np.array([self._ask_letter(
                    adapter, f"Text: {text}\n\nDoes the text belong to the topic "
                    f"\"{label}\"?\nA) yes\nB) no\nAnswer with one letter only.",
                    ["A", "B"])[0] for label in labels])
            else:
                options = "\n".join(f"{letter}) {label}" for letter, label in zip(letters, labels))
                scores = self._ask_letter(
                    adapter, f"Choose the topic that best fits the text.\n\nText: {text}\n\n"
                    f"{options}\n\nAnswer with one letter only.", letters)
            order = np.argsort(-scores, kind="stable")
            results.append(ZeroShotResult(text, [labels[i] for i in order],
                                          [float(scores[i]) for i in order]))
        return results
