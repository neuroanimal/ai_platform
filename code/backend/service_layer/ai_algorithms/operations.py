"""
The ai_algorithms operations that need no Python to use, as plain functions.

One place for the command line (``ai_algorithms_cli``) and the chat agent tools
(``algorithm_tools``), so both do the same thing. Every function returns a
JSON-serialisable ``dict`` and imports its heavy library on first use.
"""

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
    raise ValueError(f"unknown command {command!r}")


def read_text(text: Optional[str], file: Optional[str]) -> str:
    """The text argument, or the content of ``file`` (``-`` = standard input)."""
    import sys  # pylint: disable=import-outside-toplevel
    if file:
        return sys.stdin.read() if file == "-" else Path(file).read_text(encoding="utf-8")
    if text is None:
        raise ValueError("give the text as an argument or with -f FILE")
    return text
