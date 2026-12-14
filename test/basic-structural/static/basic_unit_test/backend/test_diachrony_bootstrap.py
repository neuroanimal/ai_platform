"""Diachrony bootstrap over documents and the genre baseline."""
# pylint: disable=import-outside-toplevel
import importlib
import random

import pytest

TEXT = "ai_platform.backend.service_layer.ai_algorithms.text"


def _text():
    """The text package."""
    return importlib.import_module(TEXT)


def _slices(shift: bool):
    """Two slices; ``target`` changes its context only when ``shift`` is true."""
    clusters = [[f"c{c}w{i}" for i in range(15)] for c in range(10)]
    rng = random.Random(1)
    out = {}
    for label, cluster in (("a", 0), ("b", 7 if shift else 0)):
        sents = []
        for _ in range(1200):
            sents.append(" ".join(rng.sample(clusters[rng.randrange(10)], 5)))
            if rng.random() < 0.3:
                sents.append(" ".join(["target"] + rng.sample(clusters[cluster], 4)))
        out[label] = sents
    return out


ARGS = {"vector_size": 30, "min_count": 5, "epochs": 15}


def test_bootstrap_finds_changed_word():
    """The changed word is first in every document resample."""
    pytest.importorskip("gensim")
    pytest.importorskip("scipy")
    rep = _text().bootstrap_semantic_change(
        _slices(True), [("a", "b")], n_boot=3, top_n=5, **ARGS)[("a", "b")]
    assert rep.words[0].word == "target" and rep.words[0].stable
    assert rep.words[0].share_in_top == 1.0
    assert 0.0 <= rep.top_overlap <= 1.0


def test_bootstrap_with_groups_and_baseline():
    """Whole groups are resampled; a baseline with the same top list removes the word."""
    pytest.importorskip("gensim")
    pytest.importorskip("scipy")
    text = _text()
    moved = _slices(True)
    groups = {"a": [i % 10 for i in range(len(moved["a"]))],
              "b": [i % 10 for i in range(len(moved["b"]))]}
    rep = text.bootstrap_semantic_change(moved, [("a", "b")], n_boot=3, top_n=5,
                                         groups=groups, **ARGS)[("a", "b")]
    assert rep.words[0].word == "target"
    # A baseline that reproduces the same top list removes every stable word.
    assert not text.beyond_baseline(rep, [rep])
    assert "target" in {w.word for w in text.beyond_baseline(rep, [])}
