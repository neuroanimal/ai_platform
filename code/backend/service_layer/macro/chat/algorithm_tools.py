"""
Chat-agent tools for the ai_algorithms operations (same functions as the CLI).

Text tools (translate, zero-shot, keywords, analyze, PII) take only text. The
tools that read a file (ocr, documents, kg_query) are given only when a ``root`` directory
is set, and refuse any path that resolves outside it, so the model cannot read
arbitrary files. None of the tools writes anything (no side effects).
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

from ai_platform.backend.service_layer.ai_algorithms import operations
from ai_platform.common.agent.tool import Tool


def _inside(root: Path, name: str) -> str:
    """``name`` resolved against ``root``; error if it leaves the directory."""
    path = (root / name).resolve()
    if root != path and root not in path.parents:
        raise ValueError(f"{name!r} is outside the allowed directory")
    return str(path)


def _object(properties: Dict[str, Any], required: List[str]) -> Dict[str, Any]:
    """JSON Schema of a tool's arguments."""
    return {"type": "object", "properties": properties, "required": required,
            "additionalProperties": False}


def algorithm_tools(root: Optional[str] = None) -> List[Tool]:
    """Tools for translation, zero-shot, keywords and analysis; OCR and SPARQL with ``root``."""
    text = {"type": "string"}
    tools = [
        Tool("translate_text",
             "Translate a text between languages with a local model (ISO codes, e.g. pl, en).",
             _object({"text": text, "source": {"type": "string"}, "target": {"type": "string"}},
                     ["text", "source", "target"]),
             lambda text, source, target: operations.translate([text], source, target)),
        Tool("classify_text",
             "Assign a text to one of the given labels without training (zero-shot).",
             _object({"text": text, "labels": {"type": "array", "items": {"type": "string"}}},
                     ["text", "labels"]),
             lambda text, labels: operations.zero_shot([text], labels)),
        Tool("extract_keywords", "Keywords of a text, best first.",
             _object({"text": text, "top_n": {"type": "integer", "minimum": 1, "maximum": 50},
                      "language": {"type": "string"}}, ["text"]),
             lambda text, top_n=10, language="pl": operations.keywords(
                 text, top_n=top_n, language=language)),
        Tool("analyze_text",
             "Linguistic analysis: sentences, lemmas, parts of speech, entities (spaCy; "
             "Morfeusz for Polish).",
             _object({"text": text, "language": {"type": "string"}}, ["text"]),
             lambda text, language="pl": operations.analyze(text, language)),
        Tool("detect_pii",
             "Find personal data (e-mail, phone, PESEL, NIP, IBAN, names) in a text.",
             _object({"text": text, "language": {"type": "string"}}, ["text"]),
             lambda text, language="pl": operations.pii(text, language)),
    ]
    if root:
        base = Path(root).resolve()
        tools += [
            Tool("ocr_image", "Read the text of an image file in the workspace.",
                 _object({"image": text, "handwriting": {"type": "boolean"}}, ["image"]),
                 lambda image, handwriting=False: operations.ocr(
                     _inside(base, image), handwriting=handwriting)),
            Tool("document_to_markdown",
                 "Convert a document file in the workspace (PDF, DOCX, XLSX, PPTX, HTML) "
                 "to Markdown.",
                 _object({"path": text}, ["path"]),
                 lambda path: operations.documents(_inside(base, path))),
            Tool("kg_query", "Run a SPARQL SELECT on a Turtle file in the workspace.",
                 _object({"ttl": text, "sparql": text}, ["ttl", "sparql"]),
                 lambda ttl, sparql: operations.kg_query(_inside(base, ttl), sparql)),
        ]
    return tools
