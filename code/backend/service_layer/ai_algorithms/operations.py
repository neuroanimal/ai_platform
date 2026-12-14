"""
The ai_algorithms operations that need no Python to use, as plain functions.

One place for the command line (``ai_algorithms_cli``) and the chat agent tools
(``algorithm_tools``), so both do the same thing. Every function returns a
JSON-serialisable ``dict`` and imports its heavy library on first use.
"""

# pylint: disable=invalid-name,too-many-positional-arguments
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence


def ocr(image: str, engine: str = "tesseract", lang: str = "pol+eng",
        handwriting: bool = False, segment: bool = False) -> Dict[str, Any]:
    """Text of an image: printed (``engine``) or handwritten (TrOCR)."""
    from .ocr import OCR  # pylint: disable=import-outside-toplevel
    reader = OCR(engine=engine, lang=lang)
    result = reader.recognize_handwriting(image, segment=segment) if handwriting \
        else reader.recognize(image)
    return {"engine": result.engine, "text": result.text,
            "words": [{"text": w.text, "box": list(w.box),
                       "confidence": None if w.confidence != w.confidence
                       else round(float(w.confidence), 3)} for w in result.words]}


def translate(texts: Sequence[str], source: str, target: str,
              backend: str = "marian", model: Optional[str] = None) -> Dict[str, Any]:
    """Translate ``texts`` from ``source`` to ``target`` (ISO 639-1 codes).

    ``model`` overrides the model of the backend (e.g. a MarianMT repository id).
    """
    from .text import Translator  # pylint: disable=import-outside-toplevel
    out = Translator(backend=backend, model=model).translate(list(texts), source, target)
    return {"backend": backend, "model": model, "source": source, "target": target,
            "translations": out}


def zero_shot(texts: Sequence[str], labels: Sequence[str], method: str = "embedding",
              multi_label: bool = False, model: Optional[str] = None) -> Dict[str, Any]:
    """Score every label for every text without training.

    ``model`` overrides the default embedding / NLI model of the method.
    """
    from .text import ZeroShotClassifier  # pylint: disable=import-outside-toplevel
    results = ZeroShotClassifier(method, model=model).classify(
        list(texts), list(labels), multi_label)
    return {"method": method, "model": model, "results": [
        {"text": r.text, "label": r.label,
         "scores": {lab: round(float(s), 4) for lab, s in zip(r.labels, r.scores)}}
        for r in results]}


def keywords(text: str, method: str = "yake", top_n: int = 10,
             language: str = "pl") -> Dict[str, Any]:
    """Keywords of one text, best first."""
    from .text import TextMining  # pylint: disable=import-outside-toplevel
    found = TextMining().keywords(text, method=method, top_n=top_n, language=language)
    return {"method": method, "keywords": [{"keyword": k, "score": round(s, 4)}
                                           for k, s in found]}


def analyze(text: str, language: str = "pl") -> Dict[str, Any]:
    """spaCy analysis (sentences, tokens, entities) and, for Polish, Morfeusz 2 forms."""
    from .text import LinguisticAnalyzer  # pylint: disable=import-outside-toplevel
    analyzer = LinguisticAnalyzer()
    spacy_result = analyzer.spacy_analyze(text, language)
    out: Dict[str, Any] = {"language": language, "sentences": spacy_result.sentences,
                           "tokens": spacy_result.tokens, "entities": spacy_result.entities}
    if language == "pl":
        out["morfeusz"] = [{k: m[k] for k in ("form", "lemma", "tag")}
                           for m in analyzer.morfeusz_analyze(text)]
    return out


def kg_query(ttl: str, sparql: str) -> Dict[str, Any]:
    """Load a Turtle file and run a SPARQL SELECT on it."""
    from .knowledge import KnowledgeGraph  # pylint: disable=import-outside-toplevel
    if not Path(ttl).is_file():
        raise FileNotFoundError(f"no such file: {ttl}")
    rows: List[dict] = KnowledgeGraph().load(ttl, "turtle").query(sparql)
    return {"rows": rows, "count": len(rows)}


def load_json(value: Any) -> Any:
    """A JSON value: a string is parsed as JSON, ``@FILE`` reads the JSON from FILE.

    Anything that is not a string (already a list, dict, number) is returned as it is, so
    the REST API and the MCP server can pass structured arguments to the same functions.
    """
    import json  # pylint: disable=import-outside-toplevel
    if not isinstance(value, str):
        return value
    if value.startswith("@"):
        if not Path(value[1:]).is_file():
            raise FileNotFoundError(f"no such file: {value[1:]}")
        return json.loads(Path(value[1:]).read_text(encoding="utf-8"))
    try:
        return json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f"not valid JSON: {exc}") from exc


def _rounded(values: Any, digits: int = 4) -> Any:
    """Nested numpy / Python numbers as plain rounded floats (JSON-serialisable lists)."""
    import numpy as np  # pylint: disable=import-outside-toplevel
    return np.round(np.asarray(values, dtype=float), digits).tolist()


def greedy_select(X: Any, y: Any, n_features: Optional[int] = None, cv: int = 3,
                  min_gain: float = 0.0) -> Dict[str, Any]:
    """Greedy forward feature selection (logistic regression, cross-validated accuracy)."""
    from .algorithms import greedy_forward_selection  # pylint: disable=import-outside-toplevel
    result = greedy_forward_selection(load_json(X), load_json(y), n_features=n_features,
                                      cv=cv, min_gain=min_gain)
    return {"selected": [int(i) for i in result.selected],
            "scores": [round(float(s), 4) for s in result.scores]}


def knapsack(values: Any, weights: Any, capacity: float, method: str = "dp") -> Dict[str, Any]:
    """0/1 knapsack: ``dp`` (exact, integer weights) or ``greedy`` (by value density)."""
    from .algorithms import knapsack_dp, knapsack_greedy  # pylint: disable=import-outside-toplevel
    values, weights = load_json(values), load_json(weights)
    if len(values) != len(weights):
        raise ValueError("values and weights must have the same length")
    if method == "dp":
        capacity = int(capacity) if float(capacity).is_integer() else capacity  # dp needs int
        total, chosen = knapsack_dp(values, weights, capacity)
    elif method == "greedy":
        if any(w <= 0 for w in weights):
            raise ValueError("greedy needs positive weights")
        total, chosen = knapsack_greedy(values, weights, capacity)
    else:
        raise ValueError(f"method must be dp or greedy, got {method!r}")
    return {"method": method, "total_value": float(total), "chosen": [int(i) for i in chosen]}


def lcs(a: str, b: str) -> Dict[str, Any]:
    """Longest common subsequence of two strings."""
    from .algorithms import lcs as _lcs  # pylint: disable=import-outside-toplevel
    sub = _lcs(a, b)
    return {"lcs": sub, "length": len(sub)}


def viterbi(observations: Any, start_prob: Any, trans_prob: Any,
            emit_prob: Any) -> Dict[str, Any]:
    """Most probable hidden-state path of an HMM (observations are symbol indices)."""
    from .algorithms import viterbi as _viterbi  # pylint: disable=import-outside-toplevel
    obs = [int(o) for o in load_json(observations)]
    if not obs:
        raise ValueError("observations must not be empty")
    path, log_prob = _viterbi(obs, load_json(start_prob), load_json(trans_prob),
                              load_json(emit_prob))
    return {"path": path, "log_probability": round(log_prob, 6)}


def perceptron(X: Any, y: Any, predict: Any = None, lr: float = 1.0,
               max_epochs: int = 100) -> Dict[str, Any]:
    """Train a Rosenblatt perceptron; optionally predict the rows of ``predict``."""
    from .supervised import RosenblattPerceptron  # pylint: disable=import-outside-toplevel
    X, y = load_json(X), load_json(y)
    model = RosenblattPerceptron(lr=lr, max_epochs=max_epochs).fit(X, y)
    out: Dict[str, Any] = {"classes": model.classes_.tolist(),
                           "coef": _rounded(model.coef_), "intercept": _rounded(model.intercept_),
                           "converged": bool(model.converged_), "n_updates": int(model.n_updates_),
                           "train_accuracy": round(float(model.score(X, y)), 4)}
    if predict is not None:
        out["predictions"] = model.predict(load_json(predict)).tolist()
    return out


def rnn(X: Any, y: Any, predict: Any = None, cell: str = "gru", hidden: int = 32,
        epochs: int = 30, seed: int = 0) -> Dict[str, Any]:
    """Train an RNN / GRU / LSTM sequence classifier (needs torch); X = list of sequences."""
    from .deep_learning import RNNClassifier  # pylint: disable=import-outside-toplevel
    X, y = load_json(X), load_json(y)
    model = RNNClassifier(cell=cell, hidden=hidden, epochs=epochs, seed=seed).fit(X, y)
    classes = model.classes_.tolist()  # ty: ignore[possibly-missing-attribute]  set by fit()
    out: Dict[str, Any] = {"cell": cell, "classes": classes,
                           "loss_history": [round(float(v), 4) for v in model.loss_history_],
                           "train_accuracy": round(model.score(X, y), 4)}
    if predict is not None:
        rows = load_json(predict)
        out["predictions"] = model.predict(rows).tolist()
        out["probabilities"] = _rounded(model.predict_proba(rows))
    return out


def clip(images: Sequence[str], labels: Optional[Sequence[str]] = None,
         query: Optional[str] = None, top_k: int = 5, model: Optional[str] = None,
         template: str = "a photo of a {}") -> Dict[str, Any]:
    """CLIP on image files: zero-shot ``labels`` classification, or ``query`` text search."""
    from .deep_learning import CLIPEncoder  # pylint: disable=import-outside-toplevel
    from .deep_learning.clip import DEFAULT_MODEL  # pylint: disable=import-outside-toplevel
    if bool(labels) == bool(query):
        raise ValueError("give either labels (classification) or a query (search)")
    if not images:
        raise ValueError("at least one image is needed")
    for path in images:
        if not Path(path).is_file():
            raise FileNotFoundError(f"no such file: {path}")
    encoder = CLIPEncoder(model or DEFAULT_MODEL)
    if labels:
        res = encoder.classify(list(images), list(labels), template)
        return {"labels": res.labels, "results": [
            {"image": img, "label": pred,
             "scores": {lab: round(float(p), 4) for lab, p in zip(res.labels, row)}}
            for img, pred, row in zip(images, res.predictions, res.probabilities)]}
    hits = encoder.search(str(query), list(images), top_k)
    return {"query": query, "hits": [{"image": images[h.index], "score": round(float(h.score), 4)}
                                     for h in hits]}


def simclr(X: Any, epochs: int = 10, embedding: int = 16, seed: int = 0,
           random_state: Optional[int] = None) -> Dict[str, Any]:
    """Contrastive pre-training (SimCLR) on unlabelled images; returns loss and embeddings.

    Args:
        X: (N, H, W) or (N, C, H, W) as nested lists.
        epochs: training epochs.
        embedding: embedding size.
        seed: random seed (older name).
        random_state: same as ``seed``, the name used by the other modules; wins when given.

    Returns:
        ``{"loss_history": [...], "embeddings": [[...]]}``. Needs torch.
    """
    if random_state is not None:
        seed = random_state
    from .deep_learning import SimCLR  # pylint: disable=import-outside-toplevel
    import numpy as np  # pylint: disable=import-outside-toplevel
    data = np.asarray(load_json(X), dtype=np.float32)
    model = SimCLR(embedding=embedding, epochs=epochs, seed=seed).fit(data)
    return {"loss_history": [round(float(v), 4) for v in model.loss_history_],
            "embeddings": _rounded(model.encode(data))}


def pii(text: str, language: str = "pl", anonymize: bool = False, operator: str = "replace",
        entities: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """Personal data in a text (Presidio, Polish PESEL, NIP, IBAN, ...), or anonymise it."""
    from .text import PIIDetector  # pylint: disable=import-outside-toplevel
    detector = PIIDetector(languages=(language,))
    wanted = list(entities) if entities else None
    if anonymize:
        return {"language": language, "operator": operator,
                "text": detector.anonymize(text, language, operator, wanted)}
    return {"language": language, "findings": [
        {"entity_type": f.entity_type, "start": f.start, "end": f.end,
         "score": round(float(f.score), 3), "text": f.text}
        for f in detector.detect(text, language, wanted)]}


def documents(source: str) -> Dict[str, Any]:
    """A document (PDF, DOCX, XLSX, PPTX, HTML; path or URL) converted to Markdown."""
    from .text import to_markdown  # pylint: disable=import-outside-toplevel
    markdown = to_markdown(source)
    return {"source": source, "markdown": markdown, "characters": len(markdown)}


def _json_dump(result: Dict[str, Any]) -> str:
    """Compact JSON text of a result (for operations whose result is numeric data)."""
    import json  # pylint: disable=import-outside-toplevel
    return json.dumps(result, ensure_ascii=False, default=str)


def format_plain(command: str, result: Dict[str, Any]) -> str:  # pylint: disable=too-many-return-statements
    """Plain-text rendering of an operation result (``--json`` is the machine form)."""
    if command == "ocr":
        return result["text"]
    if command == "translate":
        return "\n".join(result["translations"])
    if command == "zero-shot":
        return "\n".join(f"{r['label']}\t{r['scores'][r['label']]:.3f}\t{r['text']}"
                         for r in result["results"])
    if command == "keywords":
        return "\n".join(f"{k['score']:.3f}\t{k['keyword']}" for k in result["keywords"])
    if command == "analyze":
        lines = [f"{t['text']}\t{t['lemma']}\t{t['pos']}\t{t['morph']}"
                 for t in result["tokens"]]
        lines += [f"[{e['label']}] {e['text']}" for e in result["entities"]]
        return "\n".join(lines)
    if command == "kg-query":
        return "\n".join("\t".join(f"{k}={v}" for k, v in row.items())
                         for row in result["rows"])
    if command in ("greedy", "perceptron", "rnn", "simclr", "viterbi", "clip"):
        return _json_dump(result)
    if command == "knapsack":
        return f"{result['total_value']}\t{result['chosen']}"
    if command == "lcs":
        return result["lcs"]
    if command == "pii":
        if "text" in result:
            return result["text"]
        return "\n".join(f"{f['entity_type']}\t{f['score']:.2f}\t{f['text']}"
                         for f in result["findings"])
    if command == "documents":
        return result["markdown"]
    raise ValueError(f"unknown command {command!r}")


def read_text(text: Optional[str], file: Optional[str]) -> str:
    """The text argument, or the content of ``file`` (``-`` = standard input)."""
    import sys  # pylint: disable=import-outside-toplevel
    if file:
        return sys.stdin.read() if file == "-" else Path(file).read_text(encoding="utf-8")
    if text is None:
        raise ValueError("give the text as an argument or with -f FILE")
    return text
