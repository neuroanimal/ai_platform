# pylint: disable=invalid-name,line-too-long,import-error,missing-function-docstring,import-outside-toplevel,no-name-in-module
"""Tests that need packages of the Python 3.9 venv ``~/repo/.venv.ai39``.

auto-sklearn 0.15, Polyglot and AllenNLP 2.10 only install there; the tests skip in the other
venvs and run with ``/home/estagrz/repo/.venv.ai39/bin/python -m pytest``. Polyglot's model
server answers 403 (2026-12-14), so only its model-free functions are tested, plus sentiment pl/en (mirror, 2026-12-17).
"""
import warnings

import numpy as np
import pytest

warnings.filterwarnings("ignore")


@pytest.mark.parametrize("task", ["classification", "regression"])
def test_automl_autosklearn_backend(task):
    pytest.importorskip("autosklearn")
    from ai_platform.backend.service_layer.ai_algorithms.automl.automl import AutoML
    X = np.random.default_rng(0).standard_normal((150, 4))
    y = (X[:, 0] + X[:, 1] > 0).astype(int) if task == "classification" else X[:, 0] * 2 + X[:, 1]
    with AutoML("autosklearn") as automl:
        result = automl.fit(X, y, task, time_budget_s=60)
        assert result.backend == "autosklearn" and result.leaderboard
        assert len(automl.predict(X[:5])) == 5


def test_polyglot_language_sentences_words():
    pytest.importorskip("polyglot")
    from ai_platform.backend.service_layer.ai_algorithms.text.polyglot_nlp import PolyglotNLP
    nlp = PolyglotNLP("Bank centralny podniósł stopy procentowe. To jest drugie zdanie.")
    assert nlp.detect_language().code == "pl"
    assert len(nlp.sentences()) == 2 and "stopy" in nlp.words()


def _polyglot_model(package):
    """Skip unless the polyglot model ``package`` (e.g. ``ner2/pl``) is in ~/polyglot_data."""
    import os
    path = os.path.expanduser(os.path.join("~/polyglot_data", package))
    if not (os.path.isdir(path) and os.listdir(path)):
        pytest.skip(f"polyglot model {package} absent (GCS bucket answers 403, billing disabled)")


@pytest.mark.parametrize("lang,text", [("pl", "Adam Mickiewicz urodził się w Zaosiu."),
                                       ("en", "Barack Obama visited Paris in May.")])
def test_polyglot_ner_morphology(lang, text):
    pytest.importorskip("polyglot")
    _polyglot_model(f"ner2/{lang}")
    _polyglot_model(f"morph2/{lang}")
    from ai_platform.backend.service_layer.ai_algorithms.text.polyglot_nlp import PolyglotNLP
    nlp = PolyglotNLP(text, language=lang)
    assert nlp.entities()
    assert nlp.morphemes()


def test_polyglot_transliteration_pl():
    pytest.importorskip("polyglot")
    _polyglot_model("transliteration2/pl")
    from ai_platform.backend.service_layer.ai_algorithms.text.polyglot_nlp import PolyglotNLP
    assert PolyglotNLP("Warszawa Kraków", language="pl").transliterate("en")


@pytest.mark.parametrize("lang,good,bad,pos_text,neg_text", [
    ("pl", "dobry", "okropny", "To jest wspaniały i świetny film", "To okropny i straszny film"),
    ("en", "good", "terrible", "This is a wonderful and great movie", "This is a terrible, awful movie")])
def test_polyglot_sentiment(lang, good, bad, pos_text, neg_text):
    pytest.importorskip("polyglot")
    import os
    if not os.path.isfile(os.path.expanduser(f"~/polyglot_data/sentiment2/{lang}/{lang}.sent.pkl.tar.bz2")):
        pytest.skip(f"polyglot sentiment2/{lang} absent (see the polyglot_nlp module docstring)")
    from ai_platform.backend.service_layer.ai_algorithms.text.polyglot_nlp import PolyglotNLP
    assert PolyglotNLP("", language=lang).word_polarity(good) == 1
    assert PolyglotNLP("", language=lang).word_polarity(bad) == -1
    assert PolyglotNLP(pos_text, language=lang).polarity() > 0
    assert PolyglotNLP(neg_text, language=lang).polarity() < 0
    assert PolyglotNLP("xyzzy qwerty", language=lang).polarity() == 0.0


def test_polyglot_pickle_globals_only_numpy(tmp_path):
    pytest.importorskip("polyglot")
    import io
    import pickle
    import tarfile
    from ai_platform.backend.service_layer.ai_algorithms.text.polyglot_nlp import pickle_globals
    archive = tmp_path / "x.tar.bz2"
    payload = pickle.dumps(__import__("os").system, protocol=0)       # a hostile reference, never loaded
    with tarfile.open(archive, "w:bz2") as tar:
        info = tarfile.TarInfo("x.pkl")
        info.size = len(payload)
        tar.addfile(info, io.BytesIO(payload))
    assert any(g.startswith(("posix", "os", "nt")) for g in pickle_globals(str(archive)))


def test_allennlp_text_classifier_toy_set():
    pytest.importorskip("allennlp")
    from ai_platform.backend.service_layer.ai_algorithms.text.allennlp_wrapper import AllenNLPTextClassifier
    texts = ["good great fine", "great nice good", "bad awful poor", "awful bad terrible"] * 5
    labels = ["pos", "pos", "neg", "neg"] * 5
    clf = AllenNLPTextClassifier().fit(texts, labels)
    assert [p.label for p in clf.predict(["good nice", "terrible poor"])] == ["pos", "neg"]
