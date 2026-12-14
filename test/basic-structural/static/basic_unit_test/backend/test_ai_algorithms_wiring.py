"""The classic algorithms, perceptron, RNN, CLIP, SimCLR, PII and documents through
operations, CLI, MCP server and REST API (real algorithms where cheap, fakes for models)."""
# pylint: disable=line-too-long,invalid-name,missing-function-docstring,import-outside-toplevel,redefined-outer-name,unused-argument,import-error,no-name-in-module
import asyncio
import json

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError
from fastapi.testclient import TestClient

from ai_platform.backend.service_layer.ai_algorithms import operations
from ai_platform.backend.ui_layer.cli import ai_algorithms_cli as cli
from ai_platform.backend.ui_layer.mcp.ai_algorithms_mcp_server import mcp
from ai_platform.backend.ui_layer.rest import ai_algorithms_api_server as server

AND_X = [[0, 0], [0, 1], [1, 0], [1, 1]]
AND_Y = [0, 0, 0, 1]
HMM = {"observations": [0, 1], "start_prob": [0.6, 0.4],
       "trans_prob": [[0.7, 0.3], [0.4, 0.6]], "emit_prob": [[0.9, 0.1], [0.2, 0.8]]}


def _call(name, arguments):
    async def go():
        async with Client(mcp) as client:
            return await client.call_tool(name, arguments)
    return asyncio.run(go())


# ------------------------------------------------------------------ operations (real)

def test_knapsack_dp_beats_greedy():
    assert operations.knapsack([60, 100, 120], [10, 20, 30], 50) == {
        "method": "dp", "total_value": 220.0, "chosen": [1, 2]}
    assert operations.knapsack("[60,100,120]", "[10,20,30]", 50, "greedy")["total_value"] == 160.0
    with pytest.raises(ValueError, match="same length"):
        operations.knapsack([1], [1, 2], 3)
    with pytest.raises(ValueError, match="dp or greedy"):
        operations.knapsack([1], [1], 3, "x")


def test_lcs_and_viterbi():
    assert operations.lcs("AGGTAB", "GXTXAYB") == {"lcs": "GTAB", "length": 4}
    result = operations.viterbi(**HMM)
    assert result["path"] == [0, 1] and result["log_probability"] < 0
    with pytest.raises(ValueError, match="empty"):
        operations.viterbi([], [1], [[1]], [[1]])


def test_perceptron_learns_and():
    result = operations.perceptron(AND_X, AND_Y, predict=[[1, 1], [0, 0]])
    assert result["converged"] and result["train_accuracy"] == 1.0
    assert result["predictions"] == [1, 0]
    json.dumps(result)


def test_greedy_select_picks_informative_feature():
    X = [[0, 5], [0, 1], [0, 4], [1, 2], [1, 6], [1, 3], [0, 9], [1, 0]]
    result = operations.greedy_select(X, [0, 0, 0, 1, 1, 1, 0, 1], n_features=1, cv=2)
    assert result["selected"] == [0]


def test_load_json_forms(tmp_path):
    path = tmp_path / "x.json"
    path.write_text("[1, 2]", encoding="utf-8")
    assert operations.load_json("[3]") == [3] and operations.load_json(f"@{path}") == [1, 2]
    assert operations.load_json([4]) == [4]
    with pytest.raises(ValueError, match="not valid JSON"):
        operations.load_json("[1,")
    with pytest.raises(FileNotFoundError):
        operations.load_json("@/nonexistent.json")


def test_clip_argument_checks(tmp_path):
    with pytest.raises(ValueError, match="either labels"):
        operations.clip(["a.png"])
    with pytest.raises(ValueError, match="either labels"):
        operations.clip(["a.png"], ["x"], "q")
    with pytest.raises(FileNotFoundError):
        operations.clip([str(tmp_path / "none.png")], ["x"])


def test_clip_and_models_with_fakes(monkeypatch, tmp_path):
    from ai_platform.backend.service_layer.ai_algorithms import deep_learning
    image = tmp_path / "a.png"
    image.write_bytes(b"x")

    class FakeClip:
        """CLIPEncoder stand-in."""
        def __init__(self, *_a):
            pass

        def classify(self, images, labels, template):
            import numpy as np
            from types import SimpleNamespace
            return SimpleNamespace(labels=list(labels), predictions=[labels[0]] * len(images),
                                   probabilities=np.array([[0.9, 0.1]] * len(images)))

        def search(self, query, images, top_k):
            from types import SimpleNamespace
            return [SimpleNamespace(index=0, score=0.5)]
    monkeypatch.setattr(deep_learning, "CLIPEncoder", FakeClip)
    result = operations.clip([str(image)], ["cat", "dog"])
    assert result["results"][0]["label"] == "cat" and result["results"][0]["scores"]["dog"] == 0.1
    assert operations.clip([str(image)], query="a cat")["hits"][0]["score"] == 0.5


def test_rnn_and_simclr_real_when_torch_is_present():
    pytest.importorskip("torch")
    seqs = [[[0], [1]], [[1], [0]]] * 4
    result = operations.rnn(seqs, [0, 1] * 4, predict=[[[0], [1]]], epochs=2)
    assert len(result["loss_history"]) == 2 and len(result["predictions"]) == 1
    images = [[[float((i + j) % 3) for j in range(8)] for i in range(8)] for _ in range(6)]
    out = operations.simclr(images, epochs=1, embedding=4)
    assert len(out["embeddings"]) == 6 and len(out["embeddings"][0]) == 4


def test_pii_and_documents(tmp_path):
    pytest.importorskip("presidio_analyzer")
    found = operations.pii("mail jan@example.com", "en")["findings"]
    assert any(f["entity_type"] == "EMAIL_ADDRESS" for f in found)
    assert "jan@example.com" not in operations.pii("mail jan@example.com", "en",
                                                   anonymize=True)["text"]
    page = tmp_path / "a.html"
    page.write_text("<html><body><h1>Title</h1><p>Body</p></body></html>", encoding="utf-8")
    pytest.importorskip("markitdown")
    assert "# Title" in operations.documents(str(page))["markdown"]
    with pytest.raises(FileNotFoundError):
        operations.documents(str(tmp_path / "none.pdf"))


# ------------------------------------------------------------------ CLI

def test_cli_parser_accepts_new_commands():
    parse = cli.build_parser().parse_args
    assert parse(["knapsack", "--values", "1,2", "--weights", "1,1", "--capacity", "1"]).method == "dp"
    assert parse(["lcs", "ab", "ba"]).b == "ba"
    assert parse(["perceptron", "[[0]]", "[0]", "--lr", "0.5"]).lr == 0.5
    assert parse(["clip", "a.png", "b.png", "--labels", "x,y"]).images == ["a.png", "b.png"]
    assert parse(["pii", "--anonymize", "--operator", "mask", "t"]).operator == "mask"
    assert parse(["documents", "a.pdf"]).source == "a.pdf"
    assert parse(["rnn", "[]", "[]", "--cell", "lstm"]).cell == "lstm"
    assert parse(["simclr", "[]", "--epochs", "2"]).epochs == 2
    assert parse(["greedy", "[[1]]", "[1]", "--n-features", "1"]).n_features == 1
    assert parse(["viterbi", "--obs", "0", "--start", "1", "--trans", "[[1]]",
                  "--emit", "[[1]]"]).obs == "0"


@pytest.mark.parametrize("argv", [["knapsack", "--values", "1"], ["lcs", "a"],
                                  ["pii", "--language", "de", "t"],
                                  ["clip"], ["rnn", "[]", "[]", "--cell", "x"]])
def test_cli_bad_new_arguments_exit_2(argv):
    with pytest.raises(SystemExit) as exc:
        cli.main(argv)
    assert exc.value.code == 2


def test_cli_real_runs(capsys):
    assert cli.main(["knapsack", "--values", "60,100,120", "--weights", "10,20,30",
                     "--capacity", "50"]) == 0
    assert capsys.readouterr().out.strip() == "220.0\t[1, 2]"
    assert cli.main(["lcs", "AGGTAB", "GXTXAYB"]) == 0
    assert capsys.readouterr().out.strip() == "GTAB"
    assert cli.main(["--json", "viterbi", "--obs", "0,1", "--start", "0.6,0.4", "--trans",
                     json.dumps(HMM["trans_prob"]), "--emit", json.dumps(HMM["emit_prob"])]) == 0
    assert json.loads(capsys.readouterr().out)["path"] == [0, 1]
    assert cli.main(["perceptron", json.dumps(AND_X), json.dumps(AND_Y),
                     "--predict", "[[1,1]]"]) == 0
    assert json.loads(capsys.readouterr().out)["predictions"] == [1]


def test_cli_failures_are_exit_1(capsys):
    assert cli.main(["perceptron", "[[1,", "[1]"]) == 1
    assert "not valid JSON" in capsys.readouterr().err
    assert cli.main(["documents", "/nonexistent.pdf"]) == 1
    assert cli.main(["knapsack", "--values", "1", "--weights", "1,2", "--capacity", "3"]) == 1


def test_cli_pii_dispatch_and_plain(monkeypatch, capsys):
    seen = {}
    monkeypatch.setattr(operations, "pii", lambda *a: seen.setdefault("a", a) and {"findings": [
        {"entity_type": "EMAIL_ADDRESS", "score": 1.0, "text": "a@b.pl"}]})
    assert cli.main(["pii", "--entities", "EMAIL_ADDRESS, PERSON", "a@b.pl"]) == 0
    assert seen["a"] == ("a@b.pl", "pl", False, "replace", ["EMAIL_ADDRESS", "PERSON"])
    assert "EMAIL_ADDRESS\t1.00\ta@b.pl" in capsys.readouterr().out


# ------------------------------------------------------------------ MCP

def test_mcp_lists_new_tools():
    async def go():
        async with Client(mcp) as client:
            return {t.name for t in await client.list_tools()}
    names = asyncio.run(go())
    assert {"greedy_select", "knapsack", "lcs", "viterbi", "perceptron", "rnn", "clip", "simclr",
            "pii", "documents"} <= names


def test_mcp_real_calls_and_errors():
    assert _call("lcs", {"a": "AGGTAB", "b": "GXTXAYB"}).data["lcs"] == "GTAB"
    assert _call("knapsack", {"values": [60, 100, 120], "weights": [10, 20, 30],
                              "capacity": 50}).data["total_value"] == 220.0
    assert _call("viterbi", {"observations": HMM["observations"], "start_prob": HMM["start_prob"],
                             "trans_prob": HMM["trans_prob"],
                             "emit_prob": HMM["emit_prob"]}).data["path"] == [0, 1]
    assert _call("perceptron", {"X": AND_X, "y": AND_Y, "predict": [[1, 1]]}).data[
        "predictions"] == [1]
    with pytest.raises(ToolError, match="no such file"):
        _call("clip", {"images": ["/nonexistent.png"], "labels": ["a"]})
    with pytest.raises(ToolError, match="document not found"):
        _call("documents", {"source": "/nonexistent.pdf"})


# ------------------------------------------------------------------ REST

@pytest.fixture
def client():
    return TestClient(server.app)


def test_rest_lists_new_endpoints(client):
    paths = set(client.get("/openapi.json").json()["paths"])
    assert {"/greedy", "/knapsack", "/lcs", "/viterbi", "/perceptron", "/rnn", "/clip",
            "/simclr", "/pii", "/documents"} <= paths


def test_rest_real_calls(client):
    assert client.post("/lcs", json={"a": "AGGTAB", "b": "GXTXAYB"}).json()["lcs"] == "GTAB"
    r = client.post("/knapsack", json={"values": [60, 100, 120], "weights": [10, 20, 30],
                                       "capacity": 50, "method": "greedy"})
    assert r.json()["total_value"] == 160.0
    assert client.post("/viterbi", json=HMM).json()["path"] == [0, 1]
    r = client.post("/perceptron", json={"X": AND_X, "y": AND_Y, "predict": [[1, 1]]})
    assert r.json()["predictions"] == [1]


def test_rest_validation_and_operation_errors(client):
    assert client.post("/knapsack", json={"values": [], "weights": [], "capacity": 1}
                       ).status_code == 422
    r = client.post("/knapsack", json={"values": [1], "weights": [1], "capacity": 1,
                                       "method": "x"})
    assert r.status_code == 422 and "dp or greedy" in r.json()["detail"]


def test_rest_clip_uploads_are_temporary_files(client, monkeypatch):
    import os
    seen = {}

    def fake(paths, labels, query, top_k, model):
        seen.update(paths=list(paths), labels=labels, query=query, top_k=top_k, model=model,
                    content=[open(p, "rb").read() for p in paths])  # pylint: disable=consider-using-with
        return {"ok": True}
    monkeypatch.setattr(operations, "clip", fake)
    r = client.post("/clip", files=[("images", ("../../a.png", b"AAA")),
                                    ("images", ("b.jpg", b"BBB"))], data={"labels": "cat, dog"})
    assert r.status_code == 200
    assert seen["content"] == [b"AAA", b"BBB"] and seen["labels"] == ["cat", "dog"]
    assert seen["query"] is None and seen["model"] is None
    assert all(not os.path.exists(p) and "evil" not in p for p in seen["paths"])


def test_rest_documents_upload(client, monkeypatch):
    monkeypatch.setattr(operations, "documents", lambda path: {
        "markdown": open(path, encoding="utf-8").read()})  # pylint: disable=consider-using-with
    r = client.post("/documents", files={"document": ("a.html", b"<p>x</p>")})
    assert r.json()["markdown"] == "<p>x</p>"


def test_rest_pii(client, monkeypatch):
    monkeypatch.setattr(operations, "pii", lambda *a: {"args": list(a)})
    r = client.post("/pii", json={"text": "t", "anonymize": True, "operator": "mask"})
    assert r.json()["args"] == ["t", "pl", True, "mask", None]


# ------------------------------------------------------------------ API key

def test_rest_without_key_variable_needs_no_header(client, monkeypatch):
    monkeypatch.delenv("AIP_REST_API_KEY", raising=False)
    assert client.get("/methods").status_code == 200


def test_rest_with_key_variable_every_request_needs_the_header(client, monkeypatch):
    monkeypatch.setenv("AIP_REST_API_KEY", "s3cret")
    for method, url in (("get", "/methods"), ("get", "/docs"), ("get", "/openapi.json"),
                        ("post", "/lcs")):
        assert getattr(client, method)(url).status_code == 401
    assert client.get("/methods", headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get("/methods", headers={"X-API-Key": ""}).status_code == 401
    ok = client.post("/lcs", json={"a": "ab", "b": "ab"}, headers={"X-API-Key": "s3cret"})
    assert ok.status_code == 200 and ok.json()["lcs"] == "ab"
    assert client.get("/docs", headers={"X-API-Key": "s3cret"}).status_code == 200


def test_rest_key_is_read_on_each_request(client, monkeypatch):
    monkeypatch.setenv("AIP_REST_API_KEY", "k")
    assert client.get("/methods").status_code == 401
    monkeypatch.delenv("AIP_REST_API_KEY")
    assert client.get("/methods").status_code == 200
