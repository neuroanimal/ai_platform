"""Offline unit tests of knowledge/ontology.py, shacl.py and wikimedia.py (no network)."""
# pylint: disable=invalid-name,protected-access,unused-argument,missing-function-docstring,import-outside-toplevel
import shutil

import pytest

K = "ai_platform.backend.service_layer.ai_algorithms.knowledge"
SHAPES = """
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix kg: <http://ai-platform.local/kg/> .
kg:PersonShape a sh:NodeShape ;
    sh:targetClass kg:Person ;
    sh:property [ sh:path kg:age ; sh:minCount 1 ; sh:datatype <http://www.w3.org/2001/XMLSchema#integer> ] .
"""


def _family():
    pytest.importorskip("owlready2")
    if shutil.which("java") is None:
        pytest.skip("Java is needed by the reasoner")
    from importlib import import_module
    onto = import_module(f"{K}.ontology").Ontology.create("http://test.org/family.owl")
    onto.add_class("Person")
    onto.add_class("Parent")
    onto.add_property("hasChild", "object", "Person", "Person")
    onto.add_individual("anna", "Person")
    onto.add_individual("jan", "Person")
    onto.get("anna").hasChild = [onto.get("jan")]
    onto.equivalent_to("Parent", lambda e: e["Person"] & e["hasChild"].some(e["Person"]))
    return onto


def test_ontology_infers_defined_class():
    onto = _family()
    assert onto.reason() is True
    assert "Parent" in onto.inferred_classes("anna")
    assert "Parent" not in onto.inferred_classes("jan")


def test_ontology_inconsistency_is_reported():
    onto = _family()
    onto.add_class("Robot")
    onto.disjoint("Person", "Robot")
    onto.add_individual("r2", "Person")
    onto.get("r2").is_a.append(onto.get("Robot"))
    assert onto.is_consistent() is False


def test_ontology_save_and_load(tmp_path):
    onto = _family()
    path = str(tmp_path / "family.owl")
    onto.save(path)
    loaded = type(onto).load(path)
    assert {c.name for c in loaded.onto.classes()} == {"Person", "Parent"}


def test_ontology_unknown_entity():
    onto = _family()
    with pytest.raises(KeyError):
        onto.get("Nope")


def test_shacl_conforming_and_violating_graph():
    pytest.importorskip("pyshacl")
    from importlib import import_module
    kg_mod = import_module(K)
    shacl = import_module(f"{K}.shacl")
    kg = kg_mod.KnowledgeGraph()
    kg.graph.add((kg.namespace["ola"], kg._rdflib.RDF.type, kg.namespace["Person"]))
    kg.add("ola", "age", 30)
    assert shacl.validate(kg, SHAPES).conforms is True
    kg.graph.add((kg.namespace["ewa"], kg._rdflib.RDF.type, kg.namespace["Person"]))
    report = shacl.validate(kg, SHAPES)
    assert report.conforms is False
    assert [(v.focus_node, v.path) for v in report.violations] == [("ewa", "age")]


def test_wikimedia_helpers_with_fake_http(monkeypatch):
    from importlib import import_module
    wm = import_module(f"{K}.wikimedia")
    seen = []

    def fake_get(url, params, timeout, user_agent):
        seen.append((url, timeout, user_agent))
        if "sparql" in url:
            return {"results": {"bindings": [{"x": {"value": "Q1"}}]}}
        return {"query": {"pages": {"1": {"title": "Kot", "fullurl": "u", "extract": "tekst",
                                           "links": [{"title": "Pies"}]}}}}

    monkeypatch.setattr(wm, "_get", fake_get)
    assert wm.wikidata_query("SELECT ?x WHERE {}") == [{"x": "Q1"}]
    page = wm.wikipedia_page("Kot", "pl")
    assert (page.text, page.links, page.lang) == ("tekst", ["Pies"], "pl")
    assert "pl.wikipedia.org" in seen[1][0] and seen[0][2] == wm.USER_AGENT
    assert wm.wiktionary_entry("kot", "pl").title == "Kot"


def test_wikimedia_missing_page(monkeypatch):
    from importlib import import_module
    wm = import_module(f"{K}.wikimedia")
    monkeypatch.setattr(wm, "_get", lambda *a: {"query": {"pages": {"-1": {"missing": ""}}}})
    assert wm.wikipedia_page("Zzzzqq") is None
