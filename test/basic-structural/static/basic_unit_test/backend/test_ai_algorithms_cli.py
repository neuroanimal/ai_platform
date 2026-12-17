"""Unit tests of the ai_algorithms CLI and chat tools: arguments and wiring, no models."""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel
import json

import pytest

from ai_platform.backend.service_layer.ai_algorithms import operations
from ai_platform.backend.service_layer.macro.chat.algorithm_tools import algorithm_tools
from ai_platform.backend.service_layer.macro.chat.chat_service import Skills
from ai_platform.backend.ui_layer.cli import ai_algorithms_cli as cli


def test_parser_accepts_every_command():
    parse = cli.build_parser().parse_args
    assert parse(["ocr", "a.png", "--engine", "easyocr", "--handwriting"]).handwriting
    args = parse(["translate", "--source", "pl", "--target", "en", "cześć"])
    assert (args.source, args.target, args.text, args.backend) == ("pl", "en", "cześć", "marian")
    assert parse(["zero-shot", "--labels", "a,b", "tekst"]).labels == "a,b"
    assert parse(["keywords", "-f", "x.txt", "--top", "3"]).top == 3
    assert parse(["analyze", "--language", "en", "text"]).language == "en"
    assert parse(["--json", "kg-query", "g.ttl", "SELECT *"]).json


@pytest.mark.parametrize("argv", [[], ["bogus"], ["translate", "text"], ["zero-shot", "t"],
                                  ["ocr", "a.png", "--engine", "nope"]])
def test_bad_arguments_exit_2(argv):
    with pytest.raises(SystemExit) as exc:
        cli.main(argv)
    assert exc.value.code == 2


def test_missing_text_and_file_is_an_error(capsys):
    assert cli.main(["keywords"]) == 1
    assert "give the text" in capsys.readouterr().err


def test_text_from_file(tmp_path):
    path = tmp_path / "t.txt"
    path.write_text("zażółć gęślą", encoding="utf-8")
    assert operations.read_text(None, str(path)) == "zażółć gęślą"


def test_dispatch_plain_and_json(monkeypatch, capsys):
    monkeypatch.setattr(operations, "translate",
                        lambda texts, s, t, b="marian", m=None: {"translations": [f"{s}>{t}:{texts[0]}"]})
    assert cli.main(["translate", "--source", "pl", "--target", "en", "x"]) == 0
    assert capsys.readouterr().out.strip() == "pl>en:x"
    assert cli.main(["--json", "translate", "--source", "pl", "--target", "en", "x"]) == 0
    assert json.loads(capsys.readouterr().out)["translations"] == ["pl>en:x"]


def test_operation_failure_is_exit_1(capsys):
    assert cli.main(["kg-query", "/nonexistent.ttl", "SELECT * WHERE {?s ?p ?o}"]) == 1
    assert "no such file" in capsys.readouterr().err


def test_empty_labels_rejected(capsys):
    assert cli.main(["zero-shot", "--labels", " , ", "t"]) == 1
    assert "at least one label" in capsys.readouterr().err


def test_kg_query_real(tmp_path):
    pytest.importorskip("rdflib")
    ttl = tmp_path / "g.ttl"
    ttl.write_text("@prefix kg: <http://ai-platform.local/kg/> . kg:a kg:knows kg:b .\n")
    result = operations.kg_query(str(ttl), "SELECT ?o WHERE { kg:a kg:knows ?o }")
    assert result["count"] == 1 and result["rows"][0]["o"] == "b"


def test_tools_without_root_have_no_file_access():
    names = {t.name for t in algorithm_tools()}
    assert names == {"translate_text", "classify_text", "extract_keywords", "analyze_text",
                     "detect_pii"}


def test_file_tools_confined_to_root(tmp_path):
    tools = {t.name: t for t in algorithm_tools(str(tmp_path))}
    assert {"ocr_image", "kg_query"} <= set(tools)
    result = tools["kg_query"].call({"ttl": "../../etc/passwd", "sparql": "SELECT * WHERE {}"})
    assert not result.ok and "outside" in result.error
    assert not tools["ocr_image"].call({"image": "/etc/passwd"}).ok


def test_tool_arguments_validated():
    tool = {t.name: t for t in algorithm_tools()}["classify_text"]
    assert not tool.call({"text": "x", "labels": "not-a-list"}).ok


def test_skills_register_algorithm_tools_only_when_enabled(tmp_path):
    assert Skills().tools() == []
    names = {t.name for t in Skills(algorithms=True, workspace=str(tmp_path)).tools()}
    assert "translate_text" in names and "ocr_image" in names
    assert Skills(algorithms=True).describe()["algorithms"] is True
