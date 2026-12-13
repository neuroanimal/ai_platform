"""Integration tests of the REST server with real operations; skipped when the model is missing."""
# pylint: disable=invalid-name,missing-function-docstring,redefined-outer-name,import-outside-toplevel
import io
import os
import shutil

import pytest
from fastapi.testclient import TestClient

from ai_platform.backend.ui_layer.rest import ai_algorithms_api_server as server

DOWNLOAD = os.environ.get("AI_PLATFORM_DOWNLOAD_MODELS") == "1"
MINILM = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def need_model(repo_id: str, filename: str = "config.json") -> None:
    """Skip unless the model is cached locally (or downloads are allowed)."""
    hub = pytest.importorskip("huggingface_hub")
    if not DOWNLOAD and not isinstance(hub.try_to_load_from_cache(repo_id, filename), str):
        pytest.skip(f"{repo_id} not in the Hugging Face cache")


@pytest.fixture
def client():
    return TestClient(server.app)


def test_zero_shot_live(client):
    pytest.importorskip("sentence_transformers")
    need_model(MINILM)
    r = client.post("/zero-shot", json={"texts": ["Bank podniósł stopy procentowe."],
                                        "labels": ["sport", "ekonomia"]})
    assert r.status_code == 200 and r.json()["results"][0]["label"] == "ekonomia"


def test_translate_live(client):
    pytest.importorskip("transformers")
    need_model("Helsinki-NLP/opus-mt-pl-en")
    r = client.post("/translate", json={"texts": ["Dzień dobry"], "source": "pl",
                                        "target": "en"})
    assert r.status_code == 200 and r.json()["translations"][0]


def test_keywords_live(client):
    pytest.importorskip("yake")
    r = client.post("/keywords", json={"text": "Bank centralny podniósł stopy procentowe.",
                                       "language": "pl", "top_n": 3})
    assert r.status_code == 200 and r.json()["keywords"]


def test_analyze_live(client):
    spacy = pytest.importorskip("spacy")
    if not spacy.util.is_package("en_core_web_sm"):
        pytest.skip("en_core_web_sm not installed")
    r = client.post("/analyze", json={"text": "Alice lives in Paris.", "language": "en"})
    assert r.status_code == 200 and r.json()["tokens"]


def test_kg_query_live(client):
    pytest.importorskip("rdflib")
    ttl = b"@prefix e: <http://e/> . e:a e:p e:b ."
    r = client.post("/kg-query", files={"ttl": ("g.ttl", io.BytesIO(ttl))},
                    data={"sparql": "SELECT ?s WHERE { ?s ?p ?o }"})
    assert r.status_code == 200 and r.json()["rows"]


def test_ocr_live(client):
    pytest.importorskip("pytesseract")
    if not shutil.which("tesseract"):
        pytest.skip("tesseract binary not installed")
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (300, 80), "white")
    ImageDraw.Draw(img).text((10, 25), "HELLO", fill="black")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    r = client.post("/ocr", files={"image": ("a.png", buf.getvalue())},
                    data={"lang": "eng"})
    assert r.status_code == 200 and "text" in r.json()


def test_methods_live(client):
    assert client.get("/methods").status_code == 200
