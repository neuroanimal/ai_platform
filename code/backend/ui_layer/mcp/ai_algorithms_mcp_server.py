"""FastMCP server exposing the ai_algorithms operations over stdio.

    python -m ai_platform.backend.ui_layer.mcp.ai_algorithms_mcp_server

Same operations as ``ai_algorithms_cli`` (ocr, translate, zero_shot, keywords,
analyze, kg_query) plus ``available_methods``. The logic lives in
``ai_algorithms.operations``; this module only declares the tools. A failing
operation (missing model or library, bad file) is reported to the client as a
tool error, not as a crash of the server.
"""

from typing import Any, Dict, List, Optional

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from ai_platform.backend.service_layer.ai_algorithms import operations

mcp = FastMCP("ai-algorithms")

_EXPECTED_ERRORS = (ValueError, ImportError, OSError, RuntimeError)


def _run(name: str, func, *args) -> Dict[str, Any]:
    """Call an operation; turn the expected failures into a ToolError with a clear message."""
    try:
        return func(*args)
    except _EXPECTED_ERRORS as exc:
        raise ToolError(f"{name}: {type(exc).__name__}: {exc}") from exc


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
