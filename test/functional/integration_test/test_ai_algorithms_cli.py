"""One integration test per ai_algorithms CLI command; skipped when the model is not cached."""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel
import json
import os
import shutil

import pytest

from ai_platform.backend.ui_layer.cli import ai_algorithms_cli as cli
DOWNLOAD = os.environ.get("AI_PLATFORM_DOWNLOAD_MODELS") == "1"
MINILM = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def need_model(repo_id: str, filename: str = "config.json") -> None:
    """Skip unless the model is cached locally (or downloads are allowed)."""
    hub = pytest.importorskip("huggingface_hub")
    if not DOWNLOAD and not isinstance(hub.try_to_load_from_cache(repo_id, filename), str):
        pytest.skip(f"{repo_id} not in the Hugging Face cache")


def _run(capsys, *argv):
    code = cli.main(["--json", *argv])
    captured = capsys.readouterr()
    assert code == 0, captured.err
    return json.loads(captured.out)


def test_cli_ocr(capsys, tmp_path):
    pytest.importorskip("pytesseract")
    if not shutil.which("tesseract"):
        pytest.skip("tesseract binary not installed")
    pil = pytest.importorskip("PIL.Image")
    draw = pytest.importorskip("PIL.ImageDraw")
    image = pil.new("RGB", (300, 80), "white")
    draw.Draw(image).text((10, 25), "HELLO WORLD", fill="black")
    path = tmp_path / "t.png"
    image.save(path)
    assert "HELLO" in _run(capsys, "ocr", str(path), "--lang", "eng")["text"].upper()


def test_cli_translate(capsys):
    pytest.importorskip("transformers")
    need_model("Helsinki-NLP/opus-mt-pl-en", "config.json")
    out = _run(capsys, "translate", "--source", "pl", "--target", "en", "Dzień dobry")
    assert out["translations"][0].strip()


def test_cli_zero_shot(capsys):
    pytest.importorskip("sentence_transformers")
    need_model(MINILM)
    out = _run(capsys, "zero-shot", "--labels", "sport,ekonomia",
               "Bank centralny podniósł stopy procentowe.")
    assert out["results"][0]["label"] == "ekonomia"


def test_cli_keywords(capsys):
    pytest.importorskip("yake")
    out = _run(capsys, "keywords", "--language", "en", "--top", "3",
               "Machine translation models translate text between languages.")
    assert out["keywords"]


def test_cli_analyze(capsys):
    pytest.importorskip("spacy")
    spacy = pytest.importorskip("spacy")
    if not spacy.util.is_package("pl_core_news_sm"):
        pytest.skip("spaCy model pl_core_news_sm not installed")
    out = _run(capsys, "analyze", "--language", "pl", "Ala ma kota.")
    assert out["tokens"] and out["sentences"]


def test_cli_kg_query(capsys, tmp_path):
    pytest.importorskip("rdflib")
    ttl = tmp_path / "g.ttl"
    ttl.write_text("@prefix kg: <http://ai-platform.local/kg/> . kg:a kg:knows kg:b .\n")
    out = _run(capsys, "kg-query", str(ttl), "SELECT ?o WHERE { kg:a kg:knows ?o }")
    assert out["count"] == 1


def test_cli_translate_and_zero_shot_with_model(capsys):
    pytest.importorskip("transformers")
    pytest.importorskip("sentence_transformers")
    need_model("Helsinki-NLP/opus-mt-pl-en")
    need_model(MINILM)
    out = _run(capsys, "translate", "--source", "pl", "--target", "en",
               "--model", "Helsinki-NLP/opus-mt-pl-en", "Kot siedzi na macie.")
    assert out["model"] == "Helsinki-NLP/opus-mt-pl-en" and "cat" in out["translations"][0].lower()
    out = _run(capsys, "zero-shot", "--labels", "sport,ekonomia", "--model", MINILM,
               "Bank podniósł stopy.")
    assert out["model"] == MINILM and out["results"][0]["label"] == "ekonomia"
