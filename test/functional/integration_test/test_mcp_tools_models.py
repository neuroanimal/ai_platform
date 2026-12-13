"""Model-dependent tests of the ai_algorithms MCP tools (in-memory FastMCP client).

Each tool is called the way an MCP client calls it, against the real model or
library. A test is skipped when its library, binary or model is missing; the
Hugging Face models must be in the local cache (``AI_PLATFORM_DOWNLOAD_MODELS=1``
lets the tests download them).
"""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel
import asyncio
import os
import shutil

import pytest

pytest.importorskip("fastmcp")
from fastmcp import Client  # noqa: E402  pylint: disable=wrong-import-position

from ai_platform.backend.ui_layer.mcp.ai_algorithms_mcp_server import mcp  # noqa: E402  pylint: disable=wrong-import-position

DOWNLOAD = os.environ.get("AI_PLATFORM_DOWNLOAD_MODELS") == "1"
MINILM = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MARIAN_PL_EN = "Helsinki-NLP/opus-mt-pl-en"
NLI = "MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli"


def need_model(repo_id: str, filename: str = "config.json") -> None:
    """Skip unless the model is cached locally (or downloads are allowed)."""
    hub = pytest.importorskip("huggingface_hub")
    if DOWNLOAD:
        return
    if not isinstance(hub.try_to_load_from_cache(repo_id, filename), str):
        pytest.skip(f"{repo_id} not in the Hugging Face cache")


def _call(name, arguments):
    async def go():
        async with Client(mcp) as client:
            return (await client.call_tool(name, arguments)).data
    return asyncio.run(go())


def test_translate_pl_en():
    pytest.importorskip("transformers")
    need_model(MARIAN_PL_EN)
    data = _call("translate", {"texts": ["Kot siedzi na macie."], "source": "pl", "target": "en"})
    assert "cat" in data["translations"][0].lower()


def test_translate_with_explicit_model():
    pytest.importorskip("transformers")
    need_model(MARIAN_PL_EN)
    data = _call("translate", {"texts": ["Kot siedzi na macie."], "source": "pl",
                               "target": "en", "model": MARIAN_PL_EN})
    assert data["model"] == MARIAN_PL_EN and "cat" in data["translations"][0].lower()


def test_zero_shot_embedding():
    pytest.importorskip("sentence_transformers")
    need_model(MINILM)
    data = _call("zero_shot", {"texts": ["Mecz zakończył się wynikiem 3:1 dla gospodarzy."],
                               "labels": ["sport", "ekonomia", "polityka"]})
    assert data["results"][0]["label"] == "sport"


def test_zero_shot_with_explicit_model():
    pytest.importorskip("sentence_transformers")
    need_model(MINILM)
    data = _call("zero_shot", {"texts": ["Bank centralny podniósł stopy procentowe."],
                               "labels": ["sport", "ekonomia"], "model": MINILM})
    assert data["model"] == MINILM and data["results"][0]["label"] == "ekonomia"


def test_zero_shot_nli():
    pytest.importorskip("transformers")
    need_model(NLI)
    data = _call("zero_shot", {"texts": ["Bank centralny podniósł stopy procentowe."],
                               "labels": ["sport", "ekonomia"], "method": "nli", "model": NLI})
    assert data["results"][0]["label"] == "ekonomia"


def test_keywords_yake():
    pytest.importorskip("yake")
    data = _call("keywords", {"text": "Sztuczna inteligencja zmienia sposób, w jaki działa "
                                      "tłumaczenie maszynowe i rozpoznawanie mowy.",
                              "top_n": 3})
    assert 1 <= len(data["keywords"]) <= 3


def test_keywords_keybert():
    pytest.importorskip("keybert")
    need_model(MINILM)
    data = _call("keywords", {"text": "Bank centralny podniósł stopy procentowe, co wpłynie "
                                      "na kredyty hipoteczne i inflację.",
                              "method": "keybert", "top_n": 3})
    assert data["keywords"]


def test_analyze_polish():
    spacy = pytest.importorskip("spacy")
    if "pl_core_news_sm" not in spacy.util.get_installed_models():
        pytest.skip("spaCy model pl_core_news_sm not installed")
    data = _call("analyze", {"text": "Ala ma kota.", "language": "pl"})
    assert [t["text"] for t in data["tokens"]][:3] == ["Ala", "ma", "kota"]


def test_ocr_tesseract(tmp_path):
    pytest.importorskip("pytesseract")
    if not shutil.which("tesseract"):
        pytest.skip("tesseract binary not installed")
    from PIL import Image, ImageDraw, ImageFont
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    if not os.path.exists(font_path):
        pytest.skip("DejaVuSans font not found")
    image = Image.new("RGB", (700, 90), "white")
    ImageDraw.Draw(image).text((20, 20), "Hello world OCR test",
                               font=ImageFont.truetype(font_path, 36), fill="black")
    path = tmp_path / "line.png"
    image.save(path)
    data = _call("ocr", {"image": str(path), "engine": "tesseract", "lang": "eng"})
    assert "Hello world OCR test" in data["text"]
