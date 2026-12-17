# pylint: disable=line-too-long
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

Sentiment for pl and en works (checked 2026-12-17). Source: the Hugging Face dataset
``dcipheranalytics/polyglot3``, a small private mirror whose ``index.json`` lists 196 files; for pl and
en it holds **only** ``sentiment2/<lang>/<lang>.sent.pkl.tar.bz2`` (pl 20962 B, en 23728 B), URL
``https://huggingface.co/datasets/dcipheranalytics/polyglot3/resolve/main/<path>``. The archives are
pickles, so before use: (1) the md5 was compared with ``index.json`` (both matched; the mirror itself is
not an authority, only a consistency check), and (2) each pickle was inspected with
``pickletools.genops`` WITHOUT unpickling (:func:`pickle_globals`): only the opcodes of plain data
(lists, tuples, strings, ints, ``None``/bool) and the GLOBALs ``numpy.core.multiarray._reconstruct``,
``numpy.ndarray`` and ``numpy.dtype`` were found, nothing referencing os, subprocess or builtins. The
archive is kept as it is, at ``~/polyglot_data/sentiment2/<lang>/<lang>.sent.pkl.tar.bz2``, which is
the layout polyglot reads (an unpacked ``.pkl`` fails: it opens the file as text). Check every new
mirror file the same way before copying it there.

NER, morphology, transliteration and POS for pl and en: **no model source exists** (checked
2026-12-17: Stony Brook 403, GCS bucket 403 billing, Wayback empty, the polyglot3 mirror has 25 other
languages); use spaCy, Morfeusz 2 or Stanza instead. Embeddings exist in the mirror as
``Word2vec/polyglot_words_embeddings_pol`` (65 MB), optional and NOT downloaded.
"""
# pylint: disable=import-outside-toplevel,line-too-long
import pickletools
import tarfile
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


MAX_PICKLE_MEMBER_BYTES = 512 * 1024 * 1024


def pickle_globals(archive: str) -> List[str]:
    """List the GLOBAL references of every pickle in a ``.tar.bz2`` archive WITHOUT unpickling.

    A safe archive of plain data yields only numpy reconstructors; anything with ``os``, ``subprocess``
    or ``builtins`` must be refused by the caller. ``STACK_GLOBAL`` (protocol 4) cannot be resolved
    statically and is reported as ``"STACK_GLOBAL"`` so that it is never treated as clean.
    """
    found = []
    with tarfile.open(archive) as tar:
        for member in tar.getmembers():
            if not member.isfile():
                continue
            if member.size > MAX_PICKLE_MEMBER_BYTES:    # decompression-bomb guard
                found.append(f"OVERSIZE:{member.name}")
                continue
            data = tar.extractfile(member).read()
            for opcode, arg, _ in pickletools.genops(data):
                if opcode.name in ("GLOBAL", "INST"):
                    found.append(str(arg))
                elif opcode.name == "STACK_GLOBAL":
                    found.append("STACK_GLOBAL")
    return found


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

    def word_polarity(self, word: str) -> int:
        """Polarity of one word: 1 positive, -1 negative, 0 neutral or unknown; needs ``sentiment2``."""
        word_cls = require("polyglot.text", "polyglot").Word
        return int(self._model_call(lambda _t: word_cls(word, language=self.language).polarity))

    def polarity(self) -> float:
        """Mean polarity in [-1, 1] of the words that carry one; 0.0 when none does.

        Polyglot's own ``Text.polarity`` divides by zero in that case. Needs ``sentiment2.<lang>``
        and the language given to the constructor.
        """
        scores = [s for s in (self.word_polarity(w) for w in self.words()) if s != 0]
        return sum(scores) / len(scores) if scores else 0.0

    def _model_call(self, func):
        """Run ``func`` on the Text and turn a missing model into a clear RuntimeError."""
        try:
            return func(self._text())
        except (LookupError, OSError, ValueError) as exc:
            raise RuntimeError(f"Polyglot model missing ({exc}); the model server and Google bucket returned 403 on "
                               "2026-12-14, see PYTHON_VERSIONS.md") from exc
