"""Diachrony: a word whose context changes on purpose must rank first."""
# pylint: disable=import-outside-toplevel
import random

import pytest

pytest.importorskip("gensim")
pytest.importorskip("scipy")

TEXT = "ai_platform.backend.service_layer.ai_algorithms.text"


def _text():
    """The text package, imported after the skips above."""
    import importlib
    return importlib.import_module(TEXT)

CLUSTERS = [[f"c{c}w{i}" for i in range(15)] for c in range(10)]


def _sentences(rng, target_cluster, n=1500):
    """Topic sentences over shared clusters; ``target`` joins ``target_cluster`` only."""
    out = []
    for _ in range(n):
        cluster = rng.randrange(10)
        words = rng.sample(CLUSTERS[cluster], 5)
        out.append(" ".join(words))
        if rng.random() < 0.3:
            out.append(" ".join(["target"] + rng.sample(CLUSTERS[target_cluster], 4)))
    return out


def _corpus():
    """Two dated slices: ``target`` is used with cluster 0, then with cluster 7."""
    rng = random.Random(1)
    docs = []
    for year, cluster in ((1850, 0), (1950, 7)):
        for k, text in enumerate(_sentences(rng, cluster)):
            docs.append(_text().Document(f"{year}-{k}", text, {"date": f"{year}-01-01"}))
    docs.append(_text().Document("nodate", "x y z", {}))
    return _text().Corpus("synthetic", docs)


def test_split_by_period():
    """Years go to the right slice; undated documents are reported."""
    report = _text().split_by_period(_corpus(), [1800, 1900, 2000])
    assert list(report.slices) == ["1800-1899", "1900-1999"]
    assert len(report.slices["1800-1899"]) > 1500
    assert report.skipped == ["nodate"]


def test_changed_word_ranks_first():
    """The word whose context was replaced has the largest semantic change."""
    report = _text().split_by_period(_corpus(), [1800, 1900, 2000])
    dia = _text().Diachrony(vector_size=30, window=5, min_count=5, epochs=15).fit(report.slices)
    ranking = dia.semantic_change("1800-1899", "1900-1999", top_n=5)
    assert ranking[0].word == "target"
    # Stable cluster words stay near 0.02 with plain Procrustes; the changed word near 0.65.
    assert ranking[0].distance > ranking[1].distance + 0.2
    assert "1800-1899 -> 1900-1999" in dia.consecutive_change(top_n=3)


def test_frequency_change_significance():
    """A word that appears only in the later slice is significant."""
    slices = {"a": ["stary stary dom dom"] * 40, "b": ["stary nowy dom dom"] * 40}
    dia = _text().Diachrony(min_count=1, epochs=1, vector_size=5).fit(slices)
    top = dia.frequency_change("a", "b", top_n=3)
    assert top[0].word in ("nowy", "stary")
    assert top[0].p_value < 1e-6
    unchanged = [r for r in dia.frequency_change("a", "b", top_n=10) if r.word == "dom"][0]
    assert unchanged.p_value > 0.5
