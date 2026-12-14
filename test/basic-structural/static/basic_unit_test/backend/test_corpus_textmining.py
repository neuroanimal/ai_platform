"""A Corpus in TextMining and diachrony, and the lemma choice that prefers the form itself."""
# pylint: disable=import-outside-toplevel,too-few-public-methods
import importlib

import pytest

TEXT = "ai_platform.backend.service_layer.ai_algorithms.text"


def _text():
    """The text package."""
    return importlib.import_module(TEXT)


def _corpus():
    """Small dated corpus of two years plus one undated document."""
    mod = _text()
    docs = [mod.Document("a", "kot pije mleko kot", {"date": "1850-02-01"}),
            mod.Document("b", "pies je mięso pies", {"date": "1950-02-01"}),
            mod.Document("c", "bez daty", {})]
    return mod.Corpus("tiny", docs)


def test_textmining_corpus_equals_list():
    """A Corpus gives the same results as its list of texts."""
    pytest.importorskip("sklearn")
    corpus = _corpus()
    mining = _text().TextMining()
    assert mining.ngram_counts(corpus, 1) == mining.ngram_counts(corpus.texts(), 1)
    assert mining.tfidf_top_terms(corpus) == mining.tfidf_top_terms(corpus.texts())
    assert (mining.document_similarity(corpus) == mining.document_similarity(corpus.texts())).all()


def test_textmining_word2vec_and_keywords_take_corpus():
    """Word2vec and keywords accept a Corpus."""
    pytest.importorskip("gensim")
    pytest.importorskip("yake")
    mining = _text().TextMining()
    model = mining.train_word2vec(_corpus(), vector_size=5, min_count=1, epochs=2)
    assert "kot" in model.wv.key_to_index
    assert mining.keywords(_corpus(), top_n=3, language="pl")


def test_diachrony_fit_takes_corpus_and_edges():
    """Diachrony cuts a Corpus by year edges, counts per slice and records skipped ids."""
    pytest.importorskip("gensim")
    pytest.importorskip("scipy")
    dia = _text().Diachrony(min_count=1, epochs=1, vector_size=5)
    dia.fit(_corpus(), edges=[1800, 1900, 2000])
    assert dia.labels == ["1800-1899", "1900-1999"]
    assert dia.counts["1800-1899"]["kot"] == 2
    assert dia.skipped == ["c"]
    with pytest.raises(ValueError):
        dia.fit(_corpus())


def test_diachrony_corpus_count_only():
    """``train=False`` with a Corpus gives frequencies without gensim models."""
    pytest.importorskip("scipy")
    dia = _text().Diachrony(min_count=1).fit(_corpus(), train=False, edges=[1800, 1900, 2000])
    assert dia.models == {}
    assert dia.frequency_change("1800-1899", "1900-1999", min_total=2)


def test_lemmatise_accepts_corpus():
    """lemmatise_texts takes a Corpus."""
    pytest.importorskip("morfeusz2")
    out = _text().lemmatise_texts(_corpus())
    assert len(out) == 3


def test_lemma_prefers_the_form_itself(monkeypatch):
    """When a form is among its own lemmas it wins over a more voted lemma (ten, not tenże)."""
    pytest.importorskip("morfeusz2")
    prep = importlib.import_module(TEXT + ".diachrony_prep")

    class FakeMorfeusz:
        """Offers ``tenze`` for ``ten`` and gives ``tenze`` extra votes through ``tenzem``."""

        def analyse(self, form):
            """Two readings for ``ten``, one for the other form."""
            lemmas = {"ten": ["ten", "tenze"], "tenzem": ["tenze"]}[form]
            return [(0, 1, (form, lemma, "subst", "", "")) for lemma in lemmas]

    class FakeModule:
        """Stands in for the morfeusz2 module."""
        Morfeusz = FakeMorfeusz

    monkeypatch.setattr(prep, "require", lambda *a, **k: FakeModule)
    lemmatizer = prep.Lemmatizer(["ten ten tenzem tenzem tenzem"])
    assert lemmatizer.lemma["ten"] == "ten"
    assert lemmatizer.lemma["tenzem"] == "tenze"


def test_lemma_vote_unchanged_without_form_candidate(monkeypatch):
    """Without the form among the candidates the most voted lemma still wins."""
    pytest.importorskip("morfeusz2")
    prep = importlib.import_module(TEXT + ".diachrony_prep")

    class FakeMorfeusz:
        """``xa`` offers lemmas ``l1``, ``l2``; ``xb`` offers ``l2`` only."""

        def analyse(self, form):
            """Readings by form."""
            lemmas = {"xa": ["l1", "l2"], "xb": ["l2"]}[form]
            return [(0, 1, (form, lemma, "subst", "", "")) for lemma in lemmas]

    class FakeModule:
        """Stands in for the morfeusz2 module."""
        Morfeusz = FakeMorfeusz

    monkeypatch.setattr(prep, "require", lambda *a, **k: FakeModule)
    assert prep.Lemmatizer(["xa xb"]).lemma["xa"] == "l2"
