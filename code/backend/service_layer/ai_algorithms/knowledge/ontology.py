"""
OWL ontologies on owlready2: load or create, reason, inferred classes, consistency.

``Ontology`` wraps one owlready2 ``World`` (so several ontologies never share
state) and one OWL ontology in it. The reasoners HermiT (default) and Pellet
are shipped with owlready2 and need Java on the PATH.

- ``Ontology.create(iri)`` / ``Ontology.load(path_or_iri)``: new or existing OWL;
- ``add_class`` / ``add_individual`` / ``add_property``: build a small model;
- ``equivalent_to``: a defined class (necessary and sufficient condition) given
  as a function of the classes, so the reasoner can classify individuals;
- ``reason()``: run the reasoner and write the inferences into the world;
- ``is_consistent()``: ``False`` when the ontology has no model (reasoner says so);
- ``inferred_classes(individual)`` / ``inferred_subclasses(name)``: after ``reason()``.
"""
from typing import Any, Callable, Dict, List, Optional

from .._optional import require


class Ontology:
    """One OWL ontology in its own owlready2 world."""

    def __init__(self, world: Any, onto: Any):
        self._owl = require("owlready2")
        self.world = world
        self.onto = onto
        self.consistent: Optional[bool] = None

    # ------------------------------------------------------------ creation
    @classmethod
    def create(cls, iri: str) -> "Ontology":
        """A new empty ontology with the given IRI."""
        owl = require("owlready2")
        world = owl.World()
        return cls(world, world.get_ontology(iri))

    @classmethod
    def load(cls, source: str) -> "Ontology":
        """Load an OWL file (RDF/XML, N-Triples, OWL/XML) from a path or IRI."""
        owl = require("owlready2")
        world = owl.World()
        if "://" not in source:
            source = "file://" + str(source) if not source.startswith("file://") else source
        return cls(world, world.get_ontology(source).load())

    def save(self, path: str, fmt: str = "rdfxml") -> None:
        """Write the ontology (``rdfxml`` or ``ntriples``)."""
        self.onto.save(file=path, format=fmt)

    # --------------------------------------------------------------- model
    def add_class(self, name: str, parent: Optional[str] = None) -> Any:
        """Create the class ``name`` (subclass of ``parent`` or of Thing)."""
        owl = self._owl
        base = self.get(parent) if parent else owl.Thing
        with self.onto:
            return type(name, (base,), {})

    def add_property(self, name: str, kind: str = "object", domain: Optional[str] = None,
                     range_: Any = None) -> Any:
        """Create an ``object`` or ``data`` property; ``range_`` is a class name or Python type."""
        owl = self._owl
        base = owl.ObjectProperty if kind == "object" else owl.DataProperty
        with self.onto:
            prop = type(name, (base,), {})
            if domain:
                prop.domain = [self.get(domain)]
            if range_ is not None:
                prop.range = [self.get(range_) if isinstance(range_, str) else range_]
        return prop

    def add_individual(self, name: str, cls_name: str, **values: Any) -> Any:
        """Create an individual of ``cls_name``; keyword arguments set its properties."""
        with self.onto:
            individual = self.get(cls_name)(name)
            for prop, value in values.items():
                setattr(individual, prop, value)
        return individual

    def disjoint(self, *names: str) -> None:
        """Declare the classes pairwise disjoint."""
        with self.onto:
            self._owl.AllDisjoint([self.get(n) for n in names])

    def equivalent_to(self, name: str, condition: Callable[[Dict[str, Any]], Any]) -> None:
        """Make ``name`` equivalent to ``condition(entities)``.

        ``entities`` maps the names of the ontology's classes and properties to
        the objects, e.g. ``lambda e: e["Person"] & e["hasChild"].some(e["Person"])``.
        """
        entities = {e.name: e for e in list(self.onto.classes()) + list(self.onto.properties())}
        with self.onto:
            self.get(name).equivalent_to.append(condition(entities))

    def get(self, name: str) -> Any:
        """Entity of this ontology by short name; ``KeyError`` when unknown."""
        entity = self.onto[name]
        if entity is None:
            raise KeyError(f"no entity {name!r} in {self.onto.base_iri}")
        return entity

    # ------------------------------------------------------------ reasoning
    def reason(self, reasoner: str = "hermit",
               infer_property_values: Optional[bool] = None) -> bool:
        """Run ``hermit`` or ``pellet``; returns consistency and stores it.

        An inconsistent ontology is reported as ``False``, not as an exception.
        ``infer_property_values`` also writes inferred object property values (e.g. the
        inverse of a stated one) into the world; default: on for Pellet, off for HermiT.
        """
        owl = self._owl
        run = owl.sync_reasoner_hermit if reasoner == "hermit" else owl.sync_reasoner_pellet
        if infer_property_values is None:
            infer_property_values = reasoner == "pellet"
        kwargs = {"infer_property_values": True} if infer_property_values else {}
        try:
            with self.onto:
                run(self.world, debug=0, **kwargs)
            self.consistent = True
        except owl.OwlReadyInconsistentOntologyError:
            self.consistent = False
        return self.consistent

    def is_consistent(self, reasoner: str = "hermit") -> bool:
        """Consistency of the ontology (runs the reasoner when not run yet)."""
        if self.consistent is None:
            self.reason(reasoner)
        return bool(self.consistent)

    def inferred_classes(self, individual: str) -> List[str]:
        """Names of the classes of an individual, including the inferred ones."""
        ind = self.get(individual)
        return sorted(c.name for c in ind.is_a if hasattr(c, "name"))

    def inferred_subclasses(self, name: str) -> List[str]:
        """Names of all (direct and indirect) subclasses of a class."""
        return sorted(c.name for c in self.get(name).descendants() if c is not self.get(name))

    def unsatisfiable_classes(self) -> List[str]:
        """Classes equivalent to Nothing (found by the reasoner)."""
        return sorted(c.name for c in self.world.inconsistent_classes())
