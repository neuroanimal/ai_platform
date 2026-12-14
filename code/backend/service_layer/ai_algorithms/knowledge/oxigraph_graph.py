"""
``KnowledgeGraph`` on the pyoxigraph store (Rust, SPARQL 1.1) instead of rdflib.

``OxigraphKnowledgeGraph`` has the same interface and behaviour as
``KnowledgeGraph`` (same names, literals, ``kg:`` prefix, graph view, ``save`` /
``load``) and is the faster choice for bigger graphs and SPARQL. The naming
helpers still use rdflib terms, so values are converted at the boundary only.

- ``path=None`` keeps the store in memory, a directory path makes it persistent
  (RocksDB, survives the process);
- ``graph`` (used by ``shacl.validate``) is an rdflib **snapshot** of the store,
  rebuilt on every access: changing it does not change the store.
"""
from typing import Any, Iterable, List, Optional, Tuple

from .._optional import require
from .knowledge_graph import DEFAULT_NAMESPACE, KnowledgeGraph

XSD_STRING = "http://www.w3.org/2001/XMLSchema#string"
_FORMATS = {"turtle": "TURTLE", "ttl": "TURTLE", "nt": "N_TRIPLES", "ntriples": "N_TRIPLES",
            "xml": "RDF_XML", "rdf": "RDF_XML", "json-ld": "JSON_LD", "jsonld": "JSON_LD",
            "n3": "N3"}
_EXTENSIONS = {".ttl": "turtle", ".nt": "nt", ".rdf": "xml", ".xml": "xml",
               ".jsonld": "json-ld", ".n3": "n3"}


class OxigraphKnowledgeGraph(KnowledgeGraph):
    """RDF triple store with name-based helpers, backed by pyoxigraph."""

    # pylint: disable-next=super-init-not-called
    def __init__(self, namespace: str = DEFAULT_NAMESPACE, path: Optional[str] = None):
        # not super().__init__: it would create an rdflib Graph, here ``graph`` is a snapshot
        self._rdflib = require("rdflib")
        self.namespace = self._rdflib.Namespace(namespace)
        self._ox = require("pyoxigraph")
        self.store = self._ox.Store(path)

    # ------------------------------------------------------------ conversion
    def _to_ox(self, term: Any):
        """pyoxigraph term for an rdflib term."""
        ox, rdflib = self._ox, self._rdflib
        if isinstance(term, rdflib.URIRef):
            return ox.NamedNode(str(term))
        if isinstance(term, rdflib.BNode):
            return ox.BlankNode(str(term))
        if term.language:
            return ox.Literal(str(term), language=term.language)
        if term.datatype:
            return ox.Literal(str(term), datatype=ox.NamedNode(str(term.datatype)))
        return ox.Literal(str(term))

    def _from_ox(self, term: Any):
        """rdflib term for a pyoxigraph term."""
        ox, rdflib = self._ox, self._rdflib
        if isinstance(term, ox.NamedNode):
            return rdflib.URIRef(term.value)
        if isinstance(term, ox.BlankNode):
            return rdflib.BNode(term.value)
        if term.language:
            return rdflib.Literal(term.value, lang=term.language)
        if term.datatype is None or term.datatype.value == XSD_STRING:
            return rdflib.Literal(term.value)
        return rdflib.Literal(term.value, datatype=rdflib.URIRef(term.datatype.value))

    def _pattern(self, subject: Any, predicate: Any, obj: Any) -> Tuple[Any, Any, Any]:
        """pyoxigraph match pattern for names or ``None`` wildcards."""
        s, p, o = (None if v is None else self._to_ox(self._node(v))
                   for v in (subject, predicate, obj))
        return s, p, o

    def _rows(self, subject: Any = None, predicate: Any = None, obj: Any = None):
        """(s, p, o) as rdflib terms for the matching quads of the default graph."""
        s, p, o = self._pattern(subject, predicate, obj)
        for quad in self.store.quads_for_pattern(s, p, o, self._ox.DefaultGraph()):
            yield (self._from_ox(quad.subject), self._from_ox(quad.predicate),
                   self._from_ox(quad.object))

    @property
    def graph(self):
        """rdflib snapshot of the store (read-only view, e.g. for SHACL)."""
        snapshot = self._rdflib.Graph()
        snapshot.bind("kg", self.namespace)
        for triple in self._rows():
            snapshot.add(triple)
        return snapshot

    # --------------------------------------------------------------- updates
    def add(self, subject: Any, predicate: Any, obj: Any, literal: bool = False) -> None:
        """Add one triple."""
        s, p, o = (self._to_ox(self._node(subject)), self._to_ox(self._node(predicate)),
                   self._to_ox(self._node(obj, literal)))
        self.store.add(self._ox.Quad(s, p, o, self._ox.DefaultGraph()))

    def add_triples(self, triples: Iterable[Tuple[Any, Any, Any]], literal: bool = False) -> None:
        """Add many triples."""
        for s, p, o in triples:
            self.add(s, p, o, literal)

    def remove(self, subject: Any = None, predicate: Any = None, obj: Any = None) -> None:
        """Remove every triple matching the pattern (``None`` = any)."""
        s, p, o = self._pattern(subject, predicate, obj)
        for quad in list(self.store.quads_for_pattern(s, p, o, self._ox.DefaultGraph())):
            self.store.remove(quad)

    def __len__(self) -> int:
        return len(self.store)

    # --------------------------------------------------------------- queries
    def triples(self, subject: Any = None, predicate: Any = None,
                obj: Any = None) -> List[Tuple[Any, Any, Any]]:
        """Matching triples as short names / Python values (``None`` = any)."""
        return sorted(((self.name(s), self.name(p), self.name(o))
                       for s, p, o in self._rows(subject, predicate, obj)), key=str)

    def query(self, sparql: str) -> List[dict]:
        """Run a SPARQL SELECT; rows as {variable: short name or value}."""
        result = self.store.query(sparql, prefixes={"kg": str(self.namespace)})
        names = [variable.value for variable in result.variables]
        return [{name: self.name(self._from_ox(solution[name]))
                 for name in names if solution[name] is not None}
                for solution in result]

    # ------------------------------------------------------------ graph view
    def to_networkx(self, include_literals: bool = False):
        """Directed multigraph: nodes are names, edges carry ``predicate``."""
        nx = require("networkx")
        graph = nx.MultiDiGraph()
        for s, p, o in self._rows():
            if isinstance(o, self._rdflib.Literal) and not include_literals:
                continue
            graph.add_edge(self.name(s), self.name(o), predicate=self.name(p))
        return graph

    def neighbours(self, node: Any) -> List[Tuple[str, str, str]]:
        """(direction, predicate, other node) for every non-literal edge of ``node``."""
        out = [("out", self.name(p), self.name(o)) for _, p, o in self._rows(node, None, None)
               if not isinstance(o, self._rdflib.Literal)]
        inc = [("in", self.name(p), self.name(s)) for s, p, _ in self._rows(None, None, node)]
        return sorted(out) + sorted(inc)

    # ----------------------------------------------------------- persistence
    def _format(self, fmt: Optional[str], path: str):
        """pyoxigraph RdfFormat from a name or the file extension (default Turtle)."""
        if fmt is None:
            fmt = next((name for ext, name in _EXTENSIONS.items() if path.endswith(ext)), "turtle")
        try:
            return getattr(self._ox.RdfFormat, _FORMATS[fmt.lower()])
        except KeyError as exc:
            raise ValueError(f"unsupported format {fmt!r}; use one of {sorted(_FORMATS)}") from exc

    def save(self, path: str, fmt: str = "turtle") -> None:
        """Serialise to a file (the default graph only)."""
        self.store.dump(path, format=self._format(fmt, path),
                        from_graph=self._ox.DefaultGraph())

    def load(self, path: str, fmt: Optional[str] = None) -> "OxigraphKnowledgeGraph":
        """Add the triples of a file (format guessed from the extension if not given)."""
        self.store.load(path=path, format=self._format(fmt, path),
                        to_graph=self._ox.DefaultGraph())
        return self
