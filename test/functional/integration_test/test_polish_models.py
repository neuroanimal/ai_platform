"""Integration tests of the Polish-specific models (TrOCR handwriting, larger NLI).

Skipped when the model is not in the local Hugging Face cache; set
``AI_PLATFORM_DOWNLOAD_MODELS=1`` to let them download (1.3 GB for the TrOCR model).
"""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel
import os

import pytest

DOWNLOAD = os.environ.get("AI_PLATFORM_DOWNLOAD_MODELS") == "1"


def need_model(repo_id: str, filename: str = "config.json") -> None:
    """Skip unless the model is cached locally (or downloads are allowed)."""
    hub = pytest.importorskip("huggingface_hub")
    if DOWNLOAD:
        return
    if not isinstance(hub.try_to_load_from_cache(repo_id, filename), str):
        pytest.skip(f"{repo_id} not in the Hugging Face cache "
                    "(set AI_PLATFORM_DOWNLOAD_MODELS=1 to download)")

POLISH_TROCR = "PET3R12/trocr-base-polish-handwriting"
MDEBERTA = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
POLISH_LETTERS = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")


def test_htr_polish_alias_resolves():
    from ai_platform.backend.service_layer.ai_algorithms.ocr.ocr import (DEFAULT_HTR_MODEL, OCR)
    assert OCR(htr_model="polish").htr_model == POLISH_TROCR
    assert OCR(htr_model="english").htr_model == DEFAULT_HTR_MODEL
    assert OCR().htr_model == DEFAULT_HTR_MODEL
    assert OCR(htr_model="some/other-model").htr_model == "some/other-model"


def test_htr_polish_model_emits_polish_letters():
    """On printed lines (no handwriting font installed) the Polish model is not accurate,
    but unlike the English default it produces Polish letters (measured 2026-12-14)."""
    need_model(POLISH_TROCR)
    pil = pytest.importorskip("PIL.Image")
    from PIL import ImageDraw, ImageFont
    from ai_platform.backend.service_layer.ai_algorithms.ocr.ocr import OCR
    font = ImageFont.load_default(size=60)
    letters = set()
    for text in ("Zażółć gęślą jaźń", "Mała łódź płynie"):
        img = pil.new("RGB", (900, 110), "white")
        ImageDraw.Draw(img).text((20, 15), text, font=font, fill="black")
        result = OCR(htr_model="polish").recognize_handwriting(img)
        assert result.engine == f"trocr:{POLISH_TROCR}"
        letters |= set(result.text)
    assert letters & POLISH_LETTERS


def test_nli_mdeberta_polish():
    need_model(MDEBERTA)
    from ai_platform.backend.service_layer.ai_algorithms.text.zero_shot import ZeroShotClassifier
    clf = ZeroShotClassifier(method="nli", model=MDEBERTA)
    out = clf.classify(["Bank centralny podniósł stopy procentowe."],
                       ["sport", "polityka", "ekonomia", "technologia"])
    assert out[0].label == "ekonomia"
