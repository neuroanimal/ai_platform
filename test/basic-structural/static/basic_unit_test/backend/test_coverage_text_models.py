# pylint: disable=line-too-long
"""Behaviour of the text modules that normally need a model, tested with small fakes.

Covers ``polyglot_nlp``, ``allennlp_wrapper``, ``zero_shot`` and ``few_shot``: argument
validation, scoring arithmetic, error paths and the safety check of pickle archives. No model is loaded and
nothing is downloaded; the model-dependent paths are checked by the live tests.
"""
# pylint: disable=missing-function-docstring,missing-class-docstring,unused-argument,protected-access
# pylint: disable=too-few-public-methods,invalid-name,import-error,no-name-in-module
import io
import pickle
import sys
import tarfile
import types

import numpy as np
import pytest
from ai_platform.backend.service_layer.ai_algorithms.text import (allennlp_wrapper, few_shot, polyglot_nlp,
                                                                   zero_shot)



# ----------------------------------------------------------------------------- polyglot
def _archive(tmp_path, members):
    """A .tar.bz2 with the given {name: bytes} members."""
    path = tmp_path / "m.tar.bz2"
    with tarfile.open(path, "w:bz2") as tar:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return str(path)


class _Exploit:
    """Unpickling this would run a command: only its opcodes may be read."""

    def __reduce__(self):
        return (__import__("os").system, ("echo never",))


def test_pickle_globals_plain_data_has_no_globals(tmp_path):
    archive = _archive(tmp_path, {"a.pkl": pickle.dumps([1, "x", (2, None)], protocol=2)})
    assert polyglot_nlp.pickle_globals(archive) == []


def test_pickle_globals_reports_the_dangerous_reference_without_running_it(tmp_path):
    archive = _archive(tmp_path, {"a.pkl": pickle.dumps(_Exploit(), protocol=2)})
    found = polyglot_nlp.pickle_globals(archive)
    assert len(found) == 1 and found[0].endswith("system") and ("os" in found[0] or "posix" in found[0])


def test_pickle_globals_never_treats_stack_global_as_clean(tmp_path):
    archive = _archive(tmp_path, {"a.pkl": pickle.dumps(_Exploit(), protocol=4)})
    assert "STACK_GLOBAL" in polyglot_nlp.pickle_globals(archive)


def test_pickle_globals_flags_oversize_member_and_skips_directories(tmp_path, monkeypatch):
    path = tmp_path / "d.tar.bz2"
    with tarfile.open(path, "w:bz2") as tar:
        tar.addfile(_dir_info("dir"))
        info = tarfile.TarInfo("big.pkl")
        info.size = 10
        tar.addfile(info, io.BytesIO(b"0123456789"))
    monkeypatch.setattr(polyglot_nlp, "MAX_PICKLE_MEMBER_BYTES", 5)
    assert polyglot_nlp.pickle_globals(str(path)) == ["OVERSIZE:big.pkl"]


def _dir_info(name):
    info = tarfile.TarInfo(name)
    info.type = tarfile.DIRTYPE
    return info


class _FakeWord(str):
    """Word with a polarity, like polyglot's Word."""

    polarity = 0


def _fake_polyglot(monkeypatch, text_cls, word_cls=None):
    module = types.SimpleNamespace(Text=text_cls, Word=word_cls)
    monkeypatch.setattr(polyglot_nlp, "require", lambda name, pip=None: module)


def test_detect_language_marks_reliability_by_90_percent(monkeypatch):
    class Text:
        def __init__(self, text, hint_language_code=None):
            self.language = types.SimpleNamespace(code="pl", name="Polish",
                                                  confidence=95 if "dobry" in text else 40)

    _fake_polyglot(monkeypatch, Text)
    sure = polyglot_nlp.PolyglotNLP("dzień dobry").detect_language()
    unsure = polyglot_nlp.PolyglotNLP("xx").detect_language()
    assert (sure.code, sure.reliable) == ("pl", True)
    assert unsure.reliable is False and unsure.confidence == 40.0


def test_sentences_and_words_are_plain_strings(monkeypatch):
    class Text:
        def __init__(self, text, hint_language_code=None):
            self.sentences = [1, 2]
            self.words = ["a", "b", "c"]

    _fake_polyglot(monkeypatch, Text)
    nlp = polyglot_nlp.PolyglotNLP("t")
    assert nlp.sentences() == ["1", "2"] and nlp.words() == ["a", "b", "c"]


@pytest.mark.parametrize("error", [LookupError("x"), OSError("x"), ValueError("x")])
def test_model_calls_turn_missing_model_into_runtime_error(monkeypatch, error):
    class Text:
        def __init__(self, text, hint_language_code=None):
            pass

        @property
        def entities(self):
            raise error

    _fake_polyglot(monkeypatch, Text)
    with pytest.raises(RuntimeError, match="model missing"):
        polyglot_nlp.PolyglotNLP("t", "pl").entities()


def test_model_calls_do_not_swallow_other_errors(monkeypatch):
    class Text:
        def __init__(self, text, hint_language_code=None):
            pass

        def transliterate(self, target):
            raise TypeError(target)

    _fake_polyglot(monkeypatch, Text)
    with pytest.raises(TypeError):
        polyglot_nlp.PolyglotNLP("t").transliterate("en")


def test_polarity_is_mean_of_words_that_carry_one_and_zero_when_none(monkeypatch):
    nlp = polyglot_nlp.PolyglotNLP("good bad bad meh", "en")
    monkeypatch.setattr(nlp, "words", lambda: ["good", "bad", "bad", "meh"])
    monkeypatch.setattr(nlp, "word_polarity", lambda w: {"good": 1, "bad": -1}.get(w, 0))
    assert nlp.polarity() == pytest.approx(-1 / 3)
    monkeypatch.setattr(nlp, "word_polarity", lambda w: 0)
    assert nlp.polarity() == 0.0           # polyglot's own implementation would divide by zero


def test_word_polarity_passes_language_and_returns_int(monkeypatch):
    seen = {}

    class Word:
        def __init__(self, word, language=None):
            seen["args"] = (word, language)
            self.polarity = -1.0

    class Text:
        def __init__(self, text, hint_language_code=None):
            pass

    _fake_polyglot(monkeypatch, Text, Word)
    assert polyglot_nlp.PolyglotNLP("t", "en").word_polarity("bad") == -1
    assert seen["args"] == ("bad", "en")


def test_download_models_reports_each_package(monkeypatch):
    class Downloader:
        def __init__(self, **kwargs):
            assert kwargs["source"] == "google" and kwargs["server_index_url"] == "polyglot-models"

        def download(self, package, quiet):
            return package == "ner2.en"

    monkeypatch.setattr(polyglot_nlp, "require",
                        lambda name, pip=None: types.SimpleNamespace(Downloader=Downloader))
    assert polyglot_nlp.download_models(["ner2.en", "ner2.pl"]) == {"ner2.en": True, "ner2.pl": False}


# ----------------------------------------------------------------------------- allennlp
def test_allennlp_random_state_wins_over_seed():
    assert allennlp_wrapper.AllenNLPTextClassifier(seed=1, random_state=7).seed == 7
    assert allennlp_wrapper.AllenNLPTextClassifier(seed=1).seed == 1


def test_allennlp_predict_before_fit_fails_clearly():
    with pytest.raises(RuntimeError, match="fit"):
        allennlp_wrapper.AllenNLPTextClassifier().predict(["x"])


def test_allennlp_fit_names_the_package_when_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "allennlp", None)       # blocks the import
    with pytest.raises(ImportError, match="allennlp"):
        allennlp_wrapper.AllenNLPTextClassifier().fit(["a"], ["b"])


def test_allennlp_prediction_defaults_to_empty_probabilities():
    assert allennlp_wrapper.AllenNLPPrediction("x").probabilities == {}


# ----------------------------------------------------------------------------- zero shot
class _FakeEmbedder:
    """Encodes a text as a fixed vector: topic words decide the direction."""

    AXES = {"sport": 0, "ekonomia": 1}

    def encode(self, texts, normalize_embeddings=True):
        out = []
        for text in texts:
            vec = np.full(2, 0.01)
            for word, axis in self.AXES.items():
                if word in text.lower() or (word == "sport" and "mecz" in text.lower()):
                    vec[axis] = 1.0
            out.append(vec / np.linalg.norm(vec))
        return np.array(out)


def _embedding_classifier():
    clf = zero_shot.ZeroShotClassifier(method="embedding")
    clf._model = _FakeEmbedder()
    return clf


def test_zero_shot_rejects_bad_arguments():
    with pytest.raises(ValueError, match="Unknown zero-shot method"):
        zero_shot.ZeroShotClassifier(method="magic")
    with pytest.raises(ValueError, match="Unknown backend"):
        zero_shot.ZeroShotClassifier(method="nli", backend="tpu")
    with pytest.raises(ValueError, match="method='nli' only"):
        zero_shot.ZeroShotClassifier(method="embedding", backend="onnx")


def test_zero_shot_defaults_per_method():
    assert zero_shot.ZeroShotClassifier().hypothesis_template == "{}"
    nli = zero_shot.ZeroShotClassifier(method="nli")
    assert nli.hypothesis_template == "This text is about {}." and nli.model_name == zero_shot.DEFAULT_NLI_MODEL
    assert zero_shot.ZeroShotClassifier(method="llm").model_name == zero_shot.DEFAULT_LLM_MODEL
    assert zero_shot.ZeroShotClassifier(model="m", hypothesis_template="t {}").hypothesis_template == "t {}"


def test_zero_shot_requires_a_label():
    with pytest.raises(ValueError, match="at least one label"):
        _embedding_classifier().classify(["x"], [])


def test_zero_shot_embedding_single_label_scores_sum_to_one_best_first():
    res = _embedding_classifier().classify("Wielki mecz sport", ["ekonomia", "sport"])
    assert len(res) == 1 and res[0].label == "sport" and res[0].labels[0] == "sport"
    assert sum(res[0].scores) == pytest.approx(1.0)
    assert res[0].scores == sorted(res[0].scores, reverse=True)


def test_zero_shot_embedding_multi_label_scores_are_independent_and_in_range():
    res = _embedding_classifier().classify(["sport ekonomia"], ["ekonomia", "sport"], multi_label=True)[0]
    assert all(0.0 <= s <= 1.0 for s in res.scores)
    assert sum(res.scores) > 1.0           # not normalised to 1 over the labels


def test_zero_shot_nli_wraps_single_dict_output():
    clf = zero_shot.ZeroShotClassifier(method="nli")
    calls = {}

    def pipe(texts, candidate_labels, multi_label, hypothesis_template):
        calls.update(labels=candidate_labels, multi=multi_label, tpl=hypothesis_template)
        return {"sequence": texts[0], "labels": ["b", "a"], "scores": [0.7, 0.3]}

    clf._model = pipe
    res = clf.classify("t", ["a", "b"], multi_label=True)
    assert res[0].label == "b" and res[0].scores == [0.7, 0.3]
    assert calls == {"labels": ["a", "b"], "multi": True, "tpl": "This text is about {}."}


def test_zero_shot_onnx_path_depends_on_backend():
    int8 = zero_shot.ZeroShotClassifier(method="nli", model="org/model", backend="onnx").onnx_path()
    fp32 = zero_shot.ZeroShotClassifier(method="nli", model="org/model", backend="onnx-fp32").onnx_path()
    assert int8.name == "model_int8.onnx" and fp32.name == "model_fp32.onnx"
    assert int8.parent.name == "org--model"


class _FakeSession:
    """ONNX session stand-in: entailment logit is high for the hypothesis that mentions 'sport'."""

    def run(self, _outputs, feed):
        n = feed["input_ids"].shape[0]
        logits = np.zeros((n, 3))
        logits[1, 2] = 5.0                      # second label entails (index 2), index 0 contradicts
        return [logits]


class _FakeTokenizer:
    def __call__(self, texts, hypotheses, **_):
        n = len(texts)
        return {"input_ids": np.ones((n, 3)), "attention_mask": np.ones((n, 3))}


def test_zero_shot_onnx_scoring_single_and_multi_label():
    clf = zero_shot.ZeroShotClassifier(method="nli", backend="onnx-fp32")
    clf._model = (_FakeSession(), _FakeTokenizer(), 2, 0)
    single = clf.classify(["t"], ["a", "b"])[0]
    assert single.label == "b" and sum(single.scores) == pytest.approx(1.0)
    multi = clf.classify(["t"], ["a", "b"], multi_label=True)[0]
    assert multi.label == "b" and multi.scores[0] > 0.9 and multi.scores[1] < 0.6


class _Result:
    def __init__(self, text, raw=None):
        self.text, self.raw = text, raw


def _logprobs(**letters):
    top = [{"token": k, "logprob": v} for k, v in letters.items()]
    return {"choices": [{"logprobs": {"content": [{"top_logprobs": top}]}}]}


def test_first_token_scores_is_softmax_over_letters_and_ignores_other_tokens():
    raw = _logprobs(A=-0.1, B=-2.3, **{" a": -5.0, "the": -0.0})
    scores = zero_shot.ZeroShotClassifier._first_token_scores(_Result("A", raw), ["A", "B"])
    assert scores.sum() == pytest.approx(1.0) and scores[0] > scores[1]


@pytest.mark.parametrize("raw", [None, {}, {"choices": []}, _logprobs(Z=-1.0)])
def test_first_token_scores_none_without_usable_logprobs(raw):
    assert zero_shot.ZeroShotClassifier._first_token_scores(_Result("A", raw), ["A", "B"]) is None


class _FakeLLM:
    def __init__(self, answer="B", raw=None):
        self.answer, self.raw, self.questions = answer, raw, []

    def chat_completion(self, messages, **kwargs):
        self.questions.append((messages[0]["content"], kwargs))
        return _Result(self.answer, self.raw)


def test_zero_shot_llm_without_logprobs_gives_one_hot_scores():
    llm = _FakeLLM("b")
    res = zero_shot.ZeroShotClassifier(method="llm", llm=llm).classify(["text"], ["x", "y", "z"])[0]
    assert res.label == "y" and res.scores[:1] == [1.0] and sum(res.scores) == 1.0
    assert llm.questions[0][1]["max_tokens"] == 4 and "A) x" in llm.questions[0][0]


def test_zero_shot_llm_unparsable_answer_falls_back_to_first_label():
    res = zero_shot.ZeroShotClassifier(method="llm", llm=_FakeLLM("??")).classify(["t"], ["x", "y"])[0]
    assert res.label == "x"


def test_zero_shot_llm_uses_logprobs_when_available():
    llm = _FakeLLM("A", _logprobs(A=-3.0, B=-0.1))
    res = zero_shot.ZeroShotClassifier(method="llm", llm=llm).classify(["t"], ["x", "y"])[0]
    assert res.label == "y" and 0 < res.scores[1] < 1


def test_zero_shot_llm_multi_label_asks_one_question_per_label():
    llm = _FakeLLM("A")
    res = zero_shot.ZeroShotClassifier(method="llm", llm=llm).classify(["t"], ["x", "y"], multi_label=True)[0]
    assert len(llm.questions) == 2 and set(res.labels) == {"x", "y"}


def test_zero_shot_llm_limits_label_count():
    labels = [f"l{i}" for i in range(26)]
    with pytest.raises(ValueError, match="at most 25"):
        zero_shot.ZeroShotClassifier(method="llm", llm=_FakeLLM()).classify(["t"], labels)


# ----------------------------------------------------------------------------- few shot
class _FakeEncoder:
    def encode(self, texts, normalize_embeddings=True):
        vecs = np.array([[1.0, 0.1] if "pos" in t else [0.1, 1.0] for t in texts])
        return vecs / np.linalg.norm(vecs, axis=1, keepdims=True)


def _fitted():
    clf = few_shot.FewShotClassifier()
    clf._encoder = _FakeEncoder()
    return clf.fit(["pos one", "pos two", "neg one"], ["pos", "pos", "neg"])


def test_few_shot_rejects_unknown_method():
    with pytest.raises(ValueError, match="Unknown few-shot method"):
        few_shot.FewShotClassifier(method="telepathy")


@pytest.mark.parametrize("texts,labels", [([], []), (["a"], ["x", "y"])])
def test_few_shot_fit_validates_input(texts, labels):
    with pytest.raises(ValueError, match="non-empty and of equal length"):
        few_shot.FewShotClassifier().fit(texts, labels)


def test_few_shot_prototypes_predict_and_probabilities():
    clf = _fitted()
    assert clf.classes_ == ["neg", "pos"]
    assert clf.predict(["pos three", "neg two"]) == ["pos", "neg"]
    proba = clf.predict_proba("pos three")                  # a bare string is one text
    assert proba.shape == (1, 2) and proba.sum() == pytest.approx(1.0)
    assert proba[0, 1] > proba[0, 0]


def test_few_shot_single_example_per_class_works():
    clf = few_shot.FewShotClassifier()
    clf._encoder = _FakeEncoder()
    assert clf.fit(["pos a", "neg a"], ["pos", "neg"]).predict(["pos z"]) == ["pos"]


def test_few_shot_untrained_models_refuse_to_predict():
    for method in few_shot.METHODS:
        with pytest.raises(RuntimeError, match="not trained"):
            few_shot.FewShotClassifier(method=method).predict_proba(["x"])


def test_few_shot_numeric_labels_sorted_as_text_keys():
    clf = few_shot.FewShotClassifier()
    clf._encoder = _FakeEncoder()
    clf.fit(["pos a", "neg a"], [10, 2])
    assert clf.classes_ == [10, 2]            # sorted by str(): "10" < "2"
