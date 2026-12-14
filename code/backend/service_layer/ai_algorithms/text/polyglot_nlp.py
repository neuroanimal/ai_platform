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

Google source (checked 2026-12-14): the official bucket ``polyglot-models`` is *listed* by the GCS
JSON API (``https://www.googleapis.com/storage/v1/b/polyglot-models/o?prefix=ner2/pl``) and
polyglot's downloader reads that index natively when configured as
``Downloader(server_index_url="polyglot-models", source="google")`` (the URL must be the bucket
NAME, not an https address; see ``download_models``). The **download** itself fails: every object
answers HTTP 403 with "The billing account for the owning project is disabled", so no model could
be fetched and NER, morphology, transliteration, sentiment and POS stay unverified. Listed sizes:
ner2 pl 268 kB / en 264 kB, morph2 pl 121 kB / en 109 kB, transliteration2 pl 213 kB,
sentiment2 pl 21 kB / en 24 kB, pos2 en 170 kB, embeddings2 pl 59 MB / en 25 MB. The call works
unchanged once the bucket is billable again, or when the files are placed in ``~/polyglot_data``.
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


def download_models(packages, download_dir: str = None) -> dict:
    """Download polyglot packages (e.g. ``"ner2.pl"``) from the Google bucket; id -> success.

    Needs the polyglot venv. Fails with False per package while the bucket answers 403.
    """
    downloader = require("polyglot.downloader", "polyglot").Downloader(
        server_index_url="polyglot-models", source="google", download_dir=download_dir)
    return {p: bool(downloader.download(p, quiet=True)) for p in packages}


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
            raise RuntimeError(f"Polyglot model missing ({exc}); the model server and Google bucket returned 403 on "
                               "2026-12-14, see PYTHON_VERSIONS.md") from exc
