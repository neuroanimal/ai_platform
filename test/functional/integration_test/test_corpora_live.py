"""Corpus loaders against real sources; skipped when the file or the network is missing."""
# pylint: disable=invalid-name,missing-function-docstring
import os
from pathlib import Path

import pytest

from ai_platform.backend.service_layer.ai_algorithms.text import corpora, english_sentiment

DOWNLOAD = os.environ.get("AI_PLATFORM_DOWNLOAD_MODELS") == "1"


def _cached(repo: str, filename: str) -> bool:
    hub = pytest.importorskip("huggingface_hub")
    if DOWNLOAD:
        return True
    try:
        return bool(hub.try_to_load_from_cache(repo, filename, repo_type="dataset"))
    except Exception:  # pylint: disable=broad-exception-caught
        return False


def test_polemo2_from_huggingface():
    if not _cached("allegro/klej-polemo2-in", "valid.csv"):
        pytest.skip("allegro/klej-polemo2-in not cached")
    corpus = corpora.from_huggingface("allegro/klej-polemo2-in", split="valid",
                                      files=["valid.csv"], limit=20)
    assert len(corpus) == 20 and corpus.documents[0].metadata["label"]


def test_sjp_file_if_present():
    path = Path(os.environ.get("SJP_ZIP", "/tmp/sjp12/sjp.zip"))
    corpus = corpora.from_sjp(path, limit=1000)
    if corpus is None:
        pytest.skip("no SJP word list (see corpora.SJP_SOURCES)")
    assert len(corpus) == 1000


def test_noun_phrases_with_corpora():
    pytest.importorskip("textblob")
    try:
        phrases = english_sentiment.noun_phrases("The new phone has a great screen.")
    except RuntimeError:
        pytest.skip("TextBlob NLTK corpora not installed")
    assert "great screen" in phrases
