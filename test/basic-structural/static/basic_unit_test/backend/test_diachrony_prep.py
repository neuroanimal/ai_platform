"""Diachrony preparation: spelling rules, lemmas and the multi-seed stability report."""
# pylint: disable=import-outside-toplevel
import importlib
import random

import pytest

TEXT = "ai_platform.backend.service_layer.ai_algorithms.text"


def _text():
    """The text package."""
    return importlib.import_module(TEXT)


@pytest.mark.parametrize("old,new", [
    ("potym", "potem"), ("mię", "mnie"), ("wszytko", "wszystko"), ("xiążę", "książę"),
    ("xięstwa", "księstwa"), ("okazyją", "okazją"), ("okazyjej", "okazji"),
    ("racyjej", "racji"), ("historija", "historia"), ("czem", "czym"), ("takiem", "takim"),
    ("któremi", "którymi"), ("kwestya", "kwestia"), ("moję", "moją"),
])
def test_archaic_spelling_is_normalised(old, new):
    """Each rule has a real example from the Wolne Lektury slices."""
    assert _text().normalise_spelling(old) == new


def test_modern_words_are_left_alone():
    """Words that a pattern could touch stay as they are; case is lowered."""
    modern = "kryje czemu tego temu państwo okazja książka człowiekiem pisał jakem"
    assert _text().normalise_spelling(modern) == modern
    assert _text().normalise_spelling("Potym, MIĘ!") == "potem, mnie!"


def test_lexical_rules_are_opt_in():
    """``tedy`` is a different word, not a spelling, so it needs ``lexical=True``."""
    assert _text().normalise_spelling("tedy") == "tedy"
    assert _text().normalise_spelling("tedy", lexical=True) == "więc"


def test_lemmas_merge_forms():
    """``państwa`` and ``państwo`` count together after lemmatisation."""
    pytest.importorskip("morfeusz2")
    out = _text().lemmatise_texts(["państwa państwo pisał wielką", "xyzzyq"])
    assert out[0].split() == ["państwo", "państwo", "pisać", "wielki"]
    assert out[1] == "xyzzyq"  # an unknown form stays


def test_stability_report_on_synthetic_change():
    """The word whose context changed is stable and first; the report counts seeds."""
    pytest.importorskip("gensim")
    pytest.importorskip("scipy")
    clusters = [[f"c{c}w{i}" for i in range(15)] for c in range(10)]
    rng = random.Random(1)
    slices = {}
    for label, cluster in (("a", 0), ("b", 7)):
        sents = []
        for _ in range(1200):
            sents.append(" ".join(rng.sample(clusters[rng.randrange(10)], 5)))
            if rng.random() < 0.3:
                sents.append(" ".join(["target"] + rng.sample(clusters[cluster], 4)))
        slices[label] = sents
    report = _text().stable_semantic_change(
        slices, "a", "b", seeds=(0, 1, 2), top_n=5, vector_size=30, min_count=5, epochs=15)
    assert report.words[0].word == "target"
    assert report.words[0].stable and report.words[0].seeds_in_top == 3
    assert report.words[0].std_rank < 1.0
    assert [w.word for w in report.stable_words][0] == "target"
    assert 0.0 <= report.top_overlap <= 1.0
