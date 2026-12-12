"""
Knowledge base: facts plus if-then rules, with forward-chaining inference (own).

Facts are (subject, predicate, object) triples of plain values. A rule has
premises and a conclusion, all triple patterns in which strings starting with
``?`` are variables::

    kb.add_rule([("?x", "parent", "?y"), ("?y", "parent", "?z")],
                ("?x", "grandparent", "?z"))

``infer()`` applies every rule to the facts until nothing new can be derived
(a fixpoint; Datalog-style forward chaining, so rules without negation always
terminate). ``ask(pattern)`` returns the variable bindings of matching facts,
and ``why(fact)`` the rule and premises a derived fact came from.
``to_graph()`` exports everything to a ``KnowledgeGraph`` (RDF, SPARQL).
"""
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

Triple = Tuple[Any, Any, Any]
Bindings = Dict[str, Any]


def _is_var(term: Any) -> bool:
    return isinstance(term, str) and term.startswith("?") and len(term) > 1


def _match(pattern: Triple, fact: Triple, bindings: Bindings) -> Optional[Bindings]:
    """Extend ``bindings`` so that ``pattern`` equals ``fact``, or None."""
    result = dict(bindings)
    for term, value in zip(pattern, fact):
        if _is_var(term):
            if term in result and result[term] != value:
                return None
            result[term] = value
        elif term != value:
            return None
    return result


def _substitute(pattern: Triple, bindings: Bindings) -> Triple:
    return tuple(bindings.get(t, t) if _is_var(t) else t for t in pattern)


class KnowledgeBase:
    """Facts, rules and forward chaining."""

    def __init__(self, facts: Iterable[Triple] = ()):
        self.facts: Set[Triple] = set()
        self.rules: List[Tuple[Tuple[Triple, ...], Triple, str]] = []
        self._derived: Dict[Triple, Tuple[str, Tuple[Triple, ...]]] = {}
        for fact in facts:
            self.tell(*fact)

    def tell(self, subject: Any, predicate: Any, obj: Any) -> None:
        """Add a fact."""
        self.facts.add((subject, predicate, obj))

    def add_rule(self, premises: Sequence[Triple], conclusion: Triple,
                 name: Optional[str] = None) -> None:
        """Add a rule; every variable of the conclusion must occur in a premise."""
        premise_vars = {t for p in premises for t in p if _is_var(t)}
        missing = {t for t in conclusion if _is_var(t)} - premise_vars
        if missing:
            raise ValueError(f"conclusion variables not bound by any premise: {sorted(missing)}")
        self.rules.append((tuple(tuple(p) for p in premises), tuple(conclusion),
                           name or f"rule{len(self.rules) + 1}"))

    def ask(self, pattern: Triple) -> List[Bindings]:
        """Bindings of the pattern's variables for every matching fact."""
        out = []
        for fact in self.facts:
            bound = _match(tuple(pattern), fact, {})
            if bound is not None:
                out.append(dict(bound))
        return sorted(out, key=lambda b: sorted(map(str, b.items())))

    def holds(self, subject: Any, predicate: Any, obj: Any) -> bool:
        """True if the fact is known (told or inferred)."""
        return (subject, predicate, obj) in self.facts

    def _solve(self, premises: Sequence[Triple], bindings: Bindings) -> Iterable[Bindings]:
        """Every binding that satisfies all premises (depth-first join)."""
        if not premises:
            yield bindings
            return
        first = _substitute(premises[0], bindings)
        for fact in list(self.facts):
            extended = _match(first, fact, bindings)
            if extended is not None:
                yield from self._solve(premises[1:], extended)

    def infer(self, max_rounds: int = 100) -> int:
        """Forward chaining to a fixpoint; returns how many facts were derived."""
        derived = 0
        for _ in range(max_rounds):
            new: Dict[Triple, Tuple[str, Tuple[Triple, ...]]] = {}
            for premises, conclusion, name in self.rules:
                for bindings in self._solve(premises, {}):
                    fact = _substitute(conclusion, bindings)
                    if fact not in self.facts and fact not in new:
                        new[fact] = (name, tuple(_substitute(p, bindings) for p in premises))
            if not new:
                return derived
            self.facts.update(new)
            self._derived.update(new)
            derived += len(new)
        return derived

    def why(self, subject: Any, predicate: Any, obj: Any) -> Optional[Dict[str, Any]]:
        """Rule and premises a derived fact came from; None for told or unknown facts."""
        origin = self._derived.get((subject, predicate, obj))
        if origin is None:
            return None
        return {"rule": origin[0], "premises": list(origin[1])}

    def to_graph(self, namespace: Optional[str] = None):
        """Export all facts to a ``KnowledgeGraph``."""
        from .knowledge_graph import KnowledgeGraph, DEFAULT_NAMESPACE  # pylint: disable=import-outside-toplevel
        graph = KnowledgeGraph(namespace or DEFAULT_NAMESPACE)
        graph.add_triples(self.facts)
        return graph
