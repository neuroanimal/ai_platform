"""
Polyglot (Python 3.9 venv ``~/repo/.venv.ai39``): language detection, tokens, sentences, and the
model-based tools (NER, transliteration, morphology).

Polyglot needs PyICU (ICU headers), ``pycld2`` and ``morfessor``. What needs **no model** works:
``detect_language`` (pycld2), ``sentences`` and ``words`` (ICU break iterators). NER,
transliteration and morphology need per-language model packages from
``http://polyglot.cs.stonybrook.edu/~polyglot/``; that server answers HTTP 403 for every path
(checked 2026-12-14, the Wayback Machine holds only the index), so those three methods raise a
clear ``RuntimeError`` when the model is not in ``~/polyglot_data`` and are unverified.
Polyglot is imported on first use.
"""
# pylint: disable=import-outside-toplevel
from dataclasses import dataclass
from typing import List

from .._optional import require


@dataclass
class DetectedLanguage:
    """Best language guess: ISO code, name, confidence in percent and reliability flag."""
    code: str
    name: str
    confidence: float
    reliable: bool


class PolyglotNLP:
    """Thin wrapper over ``polyglot.text.Text``; one instance works on one text."""

    def __init__(self, text: str, language: str = None):
        self.text = text
        self.language = language

    def _text(self):
        """Polyglot ``Text`` of the stored text, with the language when it was given."""
        return require("polyglot.text", "polyglot").Text(self.text, hint_language_code=self.language)

    def detect_language(self) -> DetectedLanguage:
        """Detect the language (pycld2, no model download)."""
        best = self._text().language
        return DetectedLanguage(best.code, best.name, float(best.confidence), best.confidence >= 90)

    def sentences(self) -> List[str]:
        """Sentences (ICU rules, no model)."""
        return [str(s) for s in self._text().sentences]

    def words(self) -> List[str]:
        """Words (ICU rules, no model)."""
        return [str(w) for w in self._text().words]

    def entities(self) -> List[tuple]:
        """Named entities as (tag, words); needs the ``ner2.<lang>`` model (unverified)."""
        return self._model_call(lambda t: [(e.tag, list(e)) for e in t.entities])

    def transliterate(self, target: str) -> List[str]:
        """Transliterate the words to the ``target`` language; needs ``transliteration2`` (unverified)."""
        return self._model_call(lambda t: [str(w) for w in t.transliterate(target)])

    def morphemes(self) -> List[List[str]]:
        """Morphemes per word; needs the ``morph2.<lang>`` model (unverified)."""
        return self._model_call(lambda t: [list(w.morphemes) for w in t.words])

    def _model_call(self, func):
        """Run ``func`` on the Text and turn a missing model into a clear RuntimeError."""
        try:
            return func(self._text())
        except (LookupError, OSError, ValueError) as exc:
            raise RuntimeError(f"Polyglot model missing ({exc}); the model server returned 403 on "
                               "2026-12-14, see PYTHON_VERSIONS.md") from exc
