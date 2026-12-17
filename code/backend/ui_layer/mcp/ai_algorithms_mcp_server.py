"""FastMCP server exposing the ai_algorithms operations over stdio.

    python -m ai_platform.backend.ui_layer.mcp.ai_algorithms_mcp_server

Same operations as ``ai_algorithms_cli`` (ocr, translate, zero_shot, keywords,
analyze, kg_query, greedy_select, knapsack, lcs, viterbi, perceptron, rnn, clip,
simclr, pii, documents) plus ``available_methods``. The logic lives in
``ai_algorithms.operations``; this module only declares the tools. A failing
operation (missing model or library, bad file) is reported to the client as a
tool error, not as a crash of the server.
"""

# pylint: disable=invalid-name,too-many-positional-arguments
from typing import Any, Dict, List, Optional

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from ai_platform.backend.service_layer.ai_algorithms import operations
from ai_platform.common.util.safe_input import redact

mcp = FastMCP("ai-algorithms")

_EXPECTED_ERRORS = (ValueError, ImportError, OSError, RuntimeError)


def _run(name: str, func, *args) -> Dict[str, Any]:
    """Call an operation; turn the expected failures into a ToolError with a clear message."""
    try:
        return func(*args)
    except _EXPECTED_ERRORS as exc:
        raise ToolError(redact(f"{name}: {type(exc).__name__}: {exc}")) from exc


@mcp.tool
def ocr(image: str, engine: str = "tesseract", lang: str = "pol+eng",
        handwriting: bool = False, segment: bool = False) -> Dict[str, Any]:
    """Text of an image file. engine: tesseract, easyocr or paddleocr; handwriting uses TrOCR."""
    return _run("ocr", operations.ocr, image, engine, lang, handwriting, segment)


@mcp.tool
def translate(texts: List[str], source: str, target: str,
              backend: str = "marian", model: Optional[str] = None) -> Dict[str, Any]:
    """Translate texts from source to target (ISO 639-1 codes). backend: marian or argos."""
    return _run("translate", operations.translate, texts, source, target, backend, model)


@mcp.tool
def zero_shot(texts: List[str], labels: List[str], method: str = "embedding",
              multi_label: bool = False, model: Optional[str] = None) -> Dict[str, Any]:
    """Score every label for every text without training. method: embedding or nli."""
    if not labels:
        raise ToolError("zero_shot: ValueError: at least one label is needed")
    return _run("zero_shot", operations.zero_shot, texts, labels, method, multi_label, model)


@mcp.tool
def keywords(text: str, method: str = "yake", top_n: int = 10,
             language: str = "pl") -> Dict[str, Any]:
    """Keywords of a text, best first. method: yake or keybert."""
    return _run("keywords", operations.keywords, text, method, top_n, language)


@mcp.tool
def analyze(text: str, language: str = "pl") -> Dict[str, Any]:
    """spaCy analysis (sentences, tokens, entities) and, for Polish, Morfeusz 2 forms."""
    return _run("analyze", operations.analyze, text, language)


@mcp.tool
def kg_query(ttl: str, sparql: str) -> Dict[str, Any]:
    """Load a Turtle file and run a SPARQL SELECT on it."""
    return _run("kg_query", operations.kg_query, ttl, sparql)


@mcp.tool
def greedy_select(X: Any, y: Any, n_features: Optional[int] = None, cv: int = 3,
                  min_gain: float = 0.0) -> Dict[str, Any]:
    """Greedy forward feature selection. X: matrix (rows = samples), y: labels (lists or JSON)."""
    return _run("greedy_select", operations.greedy_select, X, y, n_features, cv, min_gain)


@mcp.tool
def knapsack(values: List[float], weights: List[float], capacity: float,
             method: str = "dp") -> Dict[str, Any]:
    """0/1 knapsack. method: dp (exact, integer weights) or greedy (by value density)."""
    return _run("knapsack", operations.knapsack, values, weights, capacity, method)


@mcp.tool
def lcs(a: str, b: str) -> Dict[str, Any]:
    """Longest common subsequence of two strings."""
    return _run("lcs", operations.lcs, a, b)


@mcp.tool
def viterbi(observations: List[int], start_prob: List[float], trans_prob: List[List[float]],
            emit_prob: List[List[float]]) -> Dict[str, Any]:
    """Most probable hidden-state path of an HMM; observations are symbol indices."""
    return _run("viterbi", operations.viterbi, observations, start_prob, trans_prob, emit_prob)


@mcp.tool
def perceptron(X: Any, y: Any, predict: Any = None, lr: float = 1.0,
               max_epochs: int = 100) -> Dict[str, Any]:
    """Train a Rosenblatt perceptron on X, y; optionally classify the rows of predict."""
    return _run("perceptron", operations.perceptron, X, y, predict, lr, max_epochs)


@mcp.tool
def rnn(X: Any, y: Any, predict: Any = None, cell: str = "gru", hidden: int = 32,
        epochs: int = 30, seed: int = 0) -> Dict[str, Any]:
    """Train an RNN / GRU / LSTM sequence classifier (needs torch); X = list of sequences."""
    return _run("rnn", operations.rnn, X, y, predict, cell, hidden, epochs, seed)


@mcp.tool
def clip(images: List[str], labels: Optional[List[str]] = None, query: Optional[str] = None,
         top_k: int = 5, model: Optional[str] = None) -> Dict[str, Any]:
    """CLIP on image files: zero-shot classification into labels, or search by text query."""
    return _run("clip", operations.clip, images, labels, query, top_k, model)


@mcp.tool
def simclr(X: Any, epochs: int = 10, embedding: int = 16, seed: int = 0) -> Dict[str, Any]:
    """SimCLR pre-training on unlabelled images (N,H,W) or (N,C,H,W); loss and embeddings."""
    return _run("simclr", operations.simclr, X, epochs, embedding, seed)


@mcp.tool
def pii(text: str, language: str = "pl", anonymize: bool = False, operator: str = "replace",
        entities: Optional[List[str]] = None) -> Dict[str, Any]:
    """Detect personal data (incl. Polish PESEL, NIP, REGON, IBAN, phone) or anonymise the text."""
    return _run("pii", operations.pii, text, language, anonymize, operator, entities)


@mcp.tool
def documents(source: str) -> Dict[str, Any]:
    """Convert a document (PDF, DOCX, XLSX, PPTX, HTML; local path or URL) to Markdown."""
    return _run("documents", operations.documents, source)


@mcp.tool
def available_methods() -> Dict[str, List[str]]:
    """All methods of the ai_algorithms API, grouped by category."""
    # pylint: disable-next=import-outside-toplevel
    from ai_platform.backend.service_layer.ai_algorithms.ai_algorithms_api import AIAlgorithmsAPI
    return AIAlgorithmsAPI().get_available_methods()


def main() -> None:
    """Run the server over stdio."""
    mcp.run(show_banner=False)


if __name__ == "__main__":
    main()
