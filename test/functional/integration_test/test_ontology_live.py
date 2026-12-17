"""Live ontology tests: Pellet, inferred property values, persistent Oxigraph, remote IRI.

Each test skips by itself when Java, the library or the network is missing.
"""
# pylint: disable=wrong-import-position,import-outside-toplevel,import-error,no-name-in-module
import shutil
import socket

import pytest

pytest.importorskip("owlready2")

from ai_platform.backend.service_layer.ai_algorithms.knowledge.ontology import Ontology

needs_java = pytest.mark.skipif(shutil.which("java") is None, reason="Java not on PATH")
FOAF_IRI = "http://xmlns.com/foaf/spec/index.rdf"  # 44 KB (HEAD checked 2026-12-17)


def _reason_or_skip(onto: Ontology, reasoner: str, **kwargs) -> bool:
    """Run the reasoner; skip when owlready2's Pellet jars need a newer Java than installed."""
    owl = pytest.importorskip("owlready2")
    try:
        return onto.reason(reasoner, **kwargs)
    except owl.OwlReadyJavaError as err:
        if "UnsupportedClassVersionError" in str(err):
            pytest.skip("owlready2 Pellet jars need a newer Java than the one installed")
        raise


def _model() -> Ontology:
    """Small model: Person, Parent defined as a Person with a child, one inverse pair."""
    onto = Ontology.create("http://example.org/family.owl")
    onto.add_class("Person")
    onto.add_class("Parent", "Person")
    onto.add_property("hasChild", "object", domain="Person", range_="Person")
    onto.add_property("hasParent", "object", domain="Person", range_="Person")
    onto.get("hasParent").inverse_property = onto.get("hasChild")
    onto.add_individual("anna", "Person")
    onto.add_individual("bob", "Person")
    onto.get("anna").hasChild = [onto.get("bob")]
    return onto


@needs_java
def test_pellet_infers_property_values_and_classes():
    """Pellet writes the inverse property value (infer_property_values) into the world."""
    onto = _model()
    onto.equivalent_to("Parent", lambda e: e["Person"] & e["hasChild"].some(e["Person"]))
    assert _reason_or_skip(onto, "pellet") is True
    assert onto.get("bob").hasParent == [onto.get("anna")]
    assert "Parent" in onto.inferred_classes("anna")


@needs_java
def test_hermit_infer_property_values_flag():
    """HermiT writes the inverse value only when ``infer_property_values=True`` is passed."""
    onto = _model()
    assert onto.reason("hermit", infer_property_values=True) is True
    assert onto.get("bob").hasParent == [onto.get("anna")]


@needs_java
def test_pellet_reports_inconsistency():
    """An individual in two disjoint classes makes the ontology inconsistent, no exception."""
    onto = Ontology.create("http://example.org/zoo2.owl")
    onto.add_class("Dog")
    onto.add_class("Cat")
    onto.disjoint("Dog", "Cat")
    ind = onto.add_individual("tom", "Dog")
    ind.is_a.append(onto.get("Cat"))
    assert _reason_or_skip(onto, "pellet") is False


def test_oxigraph_persistent_store_reopens(tmp_path):
    """Write to an on-disk store, close it, reopen the path, query the same triples."""
    pytest.importorskip("pyoxigraph")
    from ai_platform.backend.service_layer.ai_algorithms.knowledge.oxigraph_graph import (
        OxigraphKnowledgeGraph)
    path = str(tmp_path / "store")
    first = OxigraphKnowledgeGraph(path=path)
    first.add_triples([("Warsaw", "capitalOf", "Poland"), ("Poland", "memberOf", "EU")])
    assert len(first) == 2
    del first
    second = OxigraphKnowledgeGraph(path=path)
    assert len(second) == 2
    rows = second.query("SELECT ?s WHERE { ?s ?p ?o } ORDER BY ?s")
    assert len(rows) == 2
    assert second.shortest_path("Warsaw", "EU") == ["Warsaw", "Poland", "EU"]


def _online() -> bool:
    """True when xmlns.com resolves and answers on port 80."""
    try:
        socket.create_connection(("xmlns.com", 80), timeout=5).close()
        return True
    except OSError:
        return False


def test_load_remote_iri():
    """Ontology.load with a http IRI (FOAF, 44 KB) finds the class Person."""
    if not _online():
        pytest.skip("no network")
    onto = Ontology.load(FOAF_IRI)
    names = {c.name for c in onto.onto.classes()}
    assert "Person" in names
