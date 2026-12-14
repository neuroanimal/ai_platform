"""Tests of the ai_algorithms REST server with FastAPI's TestClient (offline, operations faked)."""
# pylint: disable=invalid-name,missing-function-docstring,redefined-outer-name
import os

import pytest
from fastapi.testclient import TestClient

from ai_platform.backend.service_layer.ai_algorithms import operations
from ai_platform.backend.ui_layer.rest import ai_algorithms_api_server as server


@pytest.fixture
def client():
    return TestClient(server.app)


def test_openapi_lists_all_endpoints(client):
    assert client.get("/docs").status_code == 200
    paths = set(client.get("/openapi.json").json()["paths"])
    assert paths == {"/ocr", "/translate", "/zero-shot", "/keywords", "/analyze",
                     "/kg-query", "/methods", "/greedy", "/knapsack", "/lcs", "/viterbi",
                     "/perceptron", "/rnn", "/clip", "/simclr", "/pii", "/documents"}


def test_translate(client, monkeypatch):
    monkeypatch.setattr(operations, "translate", lambda *a: {"args": list(a)})
    r = client.post("/translate", json={"texts": ["Dzień dobry"], "source": "pl",
                                        "target": "en"})
    assert r.status_code == 200
    assert r.json()["args"] == [["Dzień dobry"], "pl", "en", "marian", None]


def test_zero_shot(client, monkeypatch):
    monkeypatch.setattr(operations, "zero_shot", lambda *a: {"args": list(a)})
    r = client.post("/zero-shot", json={"texts": ["x"], "labels": ["a", "b"]})
    assert r.json()["args"] == [["x"], ["a", "b"], "embedding", False, None]
    assert client.post("/zero-shot", json={"texts": ["x"], "labels": []}).status_code == 422


def test_keywords_and_analyze(client, monkeypatch):
    monkeypatch.setattr(operations, "keywords", lambda *a: {"args": list(a)})
    monkeypatch.setattr(operations, "analyze", lambda *a: {"args": list(a)})
    assert client.post("/keywords", json={"text": "t", "top_n": 3}).json()["args"] == \
        ["t", "yake", 3, "pl"]
    assert client.post("/analyze", json={"text": "t", "language": "en"}).json()["args"] == \
        ["t", "en"]


def test_ocr_upload_uses_temp_file_and_removes_it(client, monkeypatch):
    seen = {}

    def fake(path, *args):
        seen["path"], seen["args"] = path, args
        seen["content"] = open(path, "rb").read()  # pylint: disable=consider-using-with
        return {"text": "ok"}
    monkeypatch.setattr(operations, "ocr", fake)
    r = client.post("/ocr", files={"image": ("../../evil.png", b"PNGDATA")},
                    data={"engine": "easyocr", "handwriting": "true"})
    assert r.status_code == 200 and r.json() == {"text": "ok"}
    assert seen["content"] == b"PNGDATA"
    assert seen["args"] == ("easyocr", "pol+eng", True, False)
    assert "evil" not in seen["path"] and seen["path"].endswith(".png")
    assert not os.path.exists(seen["path"])


def test_kg_query_upload(client, monkeypatch):
    monkeypatch.setattr(operations, "kg_query", lambda ttl, sparql: {
        "rows": [{"sparql": sparql, "ttl": open(ttl, encoding="utf-8").read()}]})  # pylint: disable=consider-using-with
    r = client.post("/kg-query", files={"ttl": ("g.ttl", b"@prefix a: <a:> .")},
                    data={"sparql": "SELECT * WHERE {?s ?p ?o}"})
    assert r.json()["rows"][0]["ttl"] == "@prefix a: <a:> ."


def test_operation_failure_is_422_not_crash(client, monkeypatch):
    def boom(*_a):
        raise ImportError("no spacy")
    monkeypatch.setattr(operations, "analyze", boom)
    r = client.post("/analyze", json={"text": "t"})
    assert r.status_code == 422 and "no spacy" in r.json()["detail"]


def test_methods(client):
    assert "supervised" in client.get("/methods").json()


def test_default_bind_is_localhost(monkeypatch):
    called = {}
    uvicorn = pytest.importorskip("uvicorn")
    monkeypatch.setattr(uvicorn, "run", lambda app, host, port: called.update(host=host))
    server.main([])
    assert called["host"] == "127.0.0.1"
