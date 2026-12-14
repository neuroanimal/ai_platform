"""Offline tests of the Oxigraph graph backend, the LinkML wrapper and the Wikimedia helpers."""
# pylint: disable=redefined-outer-name,invalid-name,protected-access,unused-argument,missing-function-docstring,import-outside-toplevel
import warnings
from importlib import import_module

import pytest

K = "ai_platform.backend.service_layer.ai_algorithms.knowledge"
SCHEMA = """
id: http://example.org/zoo
name: zoo
prefixes:
  linkml: https://w3id.org/linkml/
  zoo: http://example.org/zoo/
default_prefix: zoo
default_range: string
imports:
  - linkml:types
classes:
  Animal:
    attributes:
      name: {required: true}
      legs: {range: integer, minimum_value: 0}
"""


# ---------------------------------------------------------------- oxigraph

@pytest.fixture(params=["rdflib", "oxigraph"])
def graph_class(request):
    """Both backends must pass the same tests."""
    pytest.importorskip("rdflib")
    pytest.importorskip("networkx")
    if request.param == "oxigraph":
        pytest.importorskip("pyoxigraph")
        return import_module(f"{K}.oxigraph_graph").OxigraphKnowledgeGraph
    return import_module(f"{K}.knowledge_graph").KnowledgeGraph


def test_graph_backends_same_behaviour(graph_class, tmp_path):
    g = graph_class()
    g.add_triples([("Warszawa", "stolicaKraju", "Polska"), ("Kraków", "leżyW", "Polska"),
                   ("Polska", "członek", "UE")])
    g.add("Warszawa", "populacja", 1860000)
    g.add("Warszawa", "opis", "stolica", literal=True)
    assert len(g) == 5
    assert g.objects("Warszawa", "populacja") == [1860000]
    assert g.objects("Warszawa", "opis") == ["stolica"]
    assert g.query("SELECT ?m WHERE { ?m kg:leżyW kg:Polska }") == [{"m": "Kraków"}]
    assert g.shortest_path("Kraków", "UE") == ["Kraków", "Polska", "UE"]
    assert ("in", "stolicaKraju", "Warszawa") in g.neighbours("Polska")
    assert ("out", "członek", "UE") in g.neighbours("Polska")
    path = tmp_path / "kg.ttl"
    g.save(str(path))
    assert len(graph_class().load(str(path))) == 5
    g.remove("Warszawa", None, None)
    assert len(g) == 2 and g.triples("Warszawa") == []


def test_oxigraph_snapshot_works_with_shacl():
    pytest.importorskip("pyoxigraph")
    pytest.importorskip("pyshacl")
    ox = import_module(f"{K}.oxigraph_graph").OxigraphKnowledgeGraph()
    ox.add("ala", "http://www.w3.org/1999/02/22-rdf-syntax-ns#type", "Person")
    ox.add("ala", "age", "x", literal=True)
    shapes = """
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix kg: <http://ai-platform.local/kg/> .
kg:S a sh:NodeShape ; sh:targetClass kg:Person ;
  sh:property [ sh:path kg:age ; sh:datatype <http://www.w3.org/2001/XMLSchema#integer> ] .
"""
    assert not import_module(f"{K}.shacl").validate(ox, shapes).conforms
    assert len(ox.graph) == 2


def test_oxigraph_rejects_unknown_format(tmp_path):
    pytest.importorskip("pyoxigraph")
    pytest.importorskip("rdflib")
    ox = import_module(f"{K}.oxigraph_graph").OxigraphKnowledgeGraph()
    with pytest.raises(ValueError):
        ox.save(str(tmp_path / "x"), "nope")


# ------------------------------------------------------------------ linkml

def test_linkml_generators_and_validation():
    pytest.importorskip("linkml")
    lm = import_module(f"{K}.linkml_schema")
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        owl = lm.to_owl(SCHEMA)
    assert "owl:Class" in owl and "Animal" in owl
    assert "sh:NodeShape" in lm.to_shacl(SCHEMA)
    assert "class Animal" in lm.to_python(SCHEMA)
    assert lm.class_names(SCHEMA) == {"Animal": ["name", "legs"]}
    assert lm.validate_data(SCHEMA, {"name": "kot", "legs": 4}, "Animal").valid
    report = lm.validate_data(SCHEMA, {"legs": -1}, "Animal")
    assert not report.valid
    assert any("required" in i.message for i in report.issues)
    assert any("minimum" in i.message for i in report.issues)


# --------------------------------------------------------------- wikimedia

class _Response:
    """Fake requests.Response."""
    def __init__(self, status, body=None, headers=None):
        self.status_code, self._body, self.headers = status, body or {}, headers or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(f"{self.status_code}")

    def json(self):
        return self._body


@pytest.fixture
def wm(monkeypatch):
    """wikimedia module with sleeping turned into a recording list."""
    pytest.importorskip("requests")
    module = import_module(f"{K}.wikimedia")
    module.slept = []
    monkeypatch.setattr(module.time, "sleep", module.slept.append)
    monkeypatch.setattr(module, "_last_request", {})
    return module


def _serve(monkeypatch, wm, responses):
    calls = []

    def fake_get(url, **kwargs):
        calls.append(url)
        item = responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr("requests.get", fake_get)
    return calls


def test_wikimedia_retries_with_backoff(monkeypatch, wm):
    calls = _serve(monkeypatch, wm, [_Response(503), _Response(429, headers={"Retry-After": "7"}),
                                     _Response(200, {"ok": 1})])
    assert wm._get("https://x.org/api", {}, 5, "ua") == {"ok": 1}
    assert len(calls) == 3
    assert 1.0 in wm.slept and 7.0 in wm.slept


def test_wikimedia_retries_connection_errors_then_gives_up(monkeypatch, wm):
    import requests
    calls = _serve(monkeypatch, wm, [requests.ConnectionError("down")] * (wm.RETRIES + 1))
    with pytest.raises(wm.WikimediaError):
        wm._get("https://x.org/api", {}, 5, "ua")
    assert len(calls) == wm.RETRIES + 1


def test_wikimedia_does_not_retry_client_errors(monkeypatch, wm):
    calls = _serve(monkeypatch, wm, [_Response(404)])
    with pytest.raises(wm.WikimediaError):
        wm._get("https://x.org/api", {}, 5, "ua")
    assert len(calls) == 1


def test_wikimedia_rate_limits_same_host(monkeypatch, wm):
    clock = [100.0]
    monkeypatch.setattr(wm.time, "monotonic", lambda: clock[0])
    _serve(monkeypatch, wm, [_Response(200, {}), _Response(200, {})])
    wm._get("https://x.org/a", {}, 5, "ua")
    wm._get("https://x.org/b", {}, 5, "ua")
    assert wm.slept == [pytest.approx(wm.MIN_INTERVAL)]


def test_wikidata_search(monkeypatch, wm):
    seen = {}

    def fake_get(url, params, timeout, user_agent):
        seen.update(params)
        return {"search": [{"id": "Q90", "label": "Paris", "description": "capital of France",
                            "concepturi": "http://www.wikidata.org/entity/Q90"}]}

    monkeypatch.setattr(wm, "_get", fake_get)
    hits = wm.wikidata_search("Paris", "en", limit=3)
    assert (hits[0].id, hits[0].label, hits[0].url) == ("Q90", "Paris",
                                                        "http://www.wikidata.org/entity/Q90")
    assert seen["action"] == "wbsearchentities" and seen["limit"] == 3
    monkeypatch.setattr(wm, "_get", lambda *a: {})
    assert wm.wikidata_search("zzzz") == []
