"""
SHACL validation of a ``KnowledgeGraph`` (pySHACL).

``validate(graph, shapes)`` checks the graph's triples against shapes given as
Turtle text, a file path or an rdflib graph, and returns a ``ShaclReport`` with
one ``ShaclViolation`` per failing constraint (focus node, path, message,
severity). The graph is not modified.
"""
import os
from dataclasses import dataclass, field
from typing import Any, List

from .._optional import require
from .knowledge_graph import KnowledgeGraph

SH = "http://www.w3.org/ns/shacl#"


@dataclass
class ShaclViolation:
    """One failing constraint."""
    focus_node: str
    path: str
    message: str
    severity: str


@dataclass
class ShaclReport:
    """Result of a SHACL validation."""
    conforms: bool
    violations: List[ShaclViolation] = field(default_factory=list)
    text: str = ""


def _shapes_graph(shapes: Any):
    """rdflib graph from Turtle text, a file path or a graph."""
    rdflib = require("rdflib")
    if isinstance(shapes, rdflib.Graph):
        return shapes
    graph = rdflib.Graph()
    if isinstance(shapes, os.PathLike) or (isinstance(shapes, str) and "\n" not in shapes
                                           and os.path.exists(shapes)):
        graph.parse(str(shapes), format="turtle")
    else:
        graph.parse(data=str(shapes), format="turtle")
    return graph


def validate(graph: KnowledgeGraph, shapes: Any, inference: str = "none") -> ShaclReport:
    """Validate ``graph`` against SHACL ``shapes`` (Turtle text, path or rdflib graph)."""
    pyshacl = require("pyshacl")
    rdflib = require("rdflib")
    conforms, results, text = pyshacl.validate(
        graph.graph, shacl_graph=_shapes_graph(shapes), inference=inference)
    ns = rdflib.Namespace(SH)
    violations = []
    for node in results.subjects(rdflib.RDF.type, ns.ValidationResult):
        message = results.value(node, ns.resultMessage)
        severity = results.value(node, ns.resultSeverity)
        violations.append(ShaclViolation(
            focus_node=graph.name(results.value(node, ns.focusNode)),
            path=str(graph.name(results.value(node, ns.resultPath))
                     if results.value(node, ns.resultPath) else ""),
            message=str(message) if message else "",
            severity=str(severity).replace(SH, "") if severity else ""))
    violations.sort(key=lambda v: (v.focus_node, v.path, v.message))
    return ShaclReport(bool(conforms), violations, text)
