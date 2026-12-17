"""
Knowledge graph on RDF (rdflib), with SPARQL and graph algorithms (networkx).

``KnowledgeGraph`` stores (subject, predicate, object) triples. Plain names are
turned into IRIs in the graph's namespace (``"Warszawa"`` ->
``<http://ai-platform.local/kg/Warszawa>``); objects added with
``literal=True`` (or numbers) become RDF literals. Queries:

- ``triples(s, p, o)``: pattern match, ``None`` is a wildcard;
- ``query(sparql)``: SPARQL 1.1; the prefix ``kg:`` is bound to the namespace;
- ``neighbours`` / ``shortest_path`` / ``to_networkx``: the graph view, edges
  labelled with their predicate.

``save`` / ``load`` use any rdflib format (``turtle``, ``xml``, ``json-ld``, ``nt``).
"""
import re
from typing import Any, Iterable, List, Optional, Tuple

from .._optional import require

DEFAULT_NAMESPACE = "http://ai-platform.local/kg/"


class KnowledgeGraph:
    """RDF triple store with name-based helpers."""

    def __init__(self, namespace: str = DEFAULT_NAMESPACE):
        rdflib = require("rdflib")
        self._rdflib = rdflib
        self.namespace = rdflib.Namespace(namespace)
        self.graph = rdflib.Graph()
        self.graph.bind("kg", self.namespace)

    # ------------------------------------------------------------ conversion
    def _node(self, value: Any, literal: bool = False):
        """IRI for a name (or an IRI given as is), literal for values."""
        rdflib = self._rdflib
        if isinstance(value, (rdflib.URIRef, rdflib.Literal)):
            return value
        if literal or isinstance(value, (int, float, bool)):
            return rdflib.Literal(value)
        text = str(value)
        if text.startswith(("http://", "https://", "urn:")):
            return rdflib.URIRef(text)
        return self.namespace[text.replace(" ", "_")]

    def name(self, node: Any) -> Any:
        """Short name of an IRI in the namespace; Python value of a literal."""
        rdflib = self._rdflib
        if isinstance(node, rdflib.Literal):
            return node.toPython()
        text = str(node)
        return text[len(str(self.namespace)):] if text.startswith(str(self.namespace)) else text

    # --------------------------------------------------------------- updates
    def add(self, subject: Any, predicate: Any, obj: Any, literal: bool = False) -> None:
        """Add one triple."""
        self.graph.add((self._node(subject), self._node(predicate), self._node(obj, literal)))

    def add_triples(self, triples: Iterable[Tuple[Any, Any, Any]], literal: bool = False) -> None:
        """Add many triples."""
        for s, p, o in triples:
            self.add(s, p, o, literal)

    def remove(self, subject: Any = None, predicate: Any = None, obj: Any = None) -> None:
        """Remove every triple matching the pattern (``None`` = any)."""
        self.graph.remove(tuple(None if v is None else self._node(v) for v in
                                (subject, predicate, obj)))

    def __len__(self) -> int:
        return len(self.graph)

    # --------------------------------------------------------------- queries
    def triples(self, subject: Any = None, predicate: Any = None,
                obj: Any = None) -> List[Tuple[Any, Any, Any]]:
        """Matching triples as short names / Python values (``None`` = any)."""
        pattern = tuple(None if v is None else self._node(v) for v in (subject, predicate, obj))
        return sorted(((self.name(s), self.name(p), self.name(o))
                       for s, p, o in self.graph.triples(pattern)), key=str)

    def objects(self, subject: Any, predicate: Any) -> List[Any]:
        """Objects of (subject, predicate, ?)."""
        return [o for _, _, o in self.triples(subject, predicate)]

    def query(self, sparql: str) -> List[dict]:
        """Run a SPARQL SELECT; rows as {variable: short name or value}.

        ``SERVICE`` (federated query: an HTTP request made by the engine) and ``FROM`` /
        ``FROM NAMED`` (load a graph from a URL or file) are refused: the query text may
        come from a client or a language model, and they turn it into SSRF or file read.
        """
        if _SPARQL_EXTERNAL.search(_strip_sparql_literals(sparql)):
            raise ValueError("SERVICE, FROM and LOAD are not allowed in a SPARQL query")
        result = self.graph.query(sparql, initNs={"kg": self.namespace})
        return [{str(var): self.name(row[var]) for var in result.vars if row[var] is not None}
                for row in result]

    # ------------------------------------------------------------ graph view
    def to_networkx(self, include_literals: bool = False):
        """Directed multigraph: nodes are names, edges carry ``predicate``."""
        nx = require("networkx")
        graph = nx.MultiDiGraph()
        for s, p, o in self.graph:
            if isinstance(o, self._rdflib.Literal) and not include_literals:
                continue
            graph.add_edge(self.name(s), self.name(o), predicate=self.name(p))
        return graph

    def neighbours(self, node: Any) -> List[Tuple[str, str, str]]:
        """(direction, predicate, other node) for every non-literal edge of ``node``."""
        iri = self._node(node)
        out = [("out", self.name(p), self.name(o))
               for _, p, o in self.graph.triples((iri, None, None))
               if not isinstance(o, self._rdflib.Literal)]
        inc = [("in", self.name(p), self.name(s))
               for s, p, _ in self.graph.triples((None, None, iri))]
        return sorted(out) + sorted(inc)

    def shortest_path(self, source: Any, target: Any) -> Optional[List[str]]:
        """Shortest chain of nodes between two nodes, ignoring edge direction."""
        nx = require("networkx")
        graph = self.to_networkx().to_undirected()
        try:
            return nx.shortest_path(graph, self.name(self._node(source)),
                                    self.name(self._node(target)))
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None

    # ----------------------------------------------------------- persistence
    def save(self, path: str, fmt: str = "turtle") -> None:
        """Serialise to a file."""
        self.graph.serialize(destination=path, format=fmt)

    def load(self, path: str, fmt: Optional[str] = None) -> "KnowledgeGraph":
        """Add the triples of a file (format guessed from the extension if not given)."""
        self.graph.parse(path, format=fmt)
        return self


_SPARQL_EXTERNAL = re.compile(r"(?i)(?<![:\w])(SERVICE|FROM|LOAD)\b(?!:)")
# pylint: disable-next=line-too-long
_SPARQL_LITERAL = re.compile(r'"""(?:.|\n)*?"""|\'\'\'(?:.|\n)*?\'\'\'|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|<[^<>\s]*>|#[^\n]*')


def _strip_sparql_literals(sparql: str) -> str:
    """Query text without string literals, IRIs and comments (a word inside is no keyword)."""
    return _SPARQL_LITERAL.sub(" ", sparql)
