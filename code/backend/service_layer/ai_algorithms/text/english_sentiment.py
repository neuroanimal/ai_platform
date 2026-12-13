"""
English sentiment and noun phrases with TextBlob.

TextBlob is a lexicon-based English toolkit: its polarity and subjectivity are
rule-based pre-assessments, not a verdict, and they are meaningless for Polish
text (use a multilingual model, see ``ZeroShotClassifier``, for that).
``noun_phrases`` needs the NLTK corpora, installed once with
``python -m textblob.download_corpora lite``. TextBlob is imported on first use.
"""
from dataclasses import dataclass, field
from typing import List

from .._optional import require


@dataclass
class SentimentResult:
    """Polarity in [-1, 1] (negative to positive) and subjectivity in [0, 1]."""
    polarity: float
    subjectivity: float
    label: str
    noun_phrases: List[str] = field(default_factory=list)


def _blob(text: str):
    """Return a TextBlob for ``text`` (imported on first use)."""
    return require("textblob").TextBlob(text)


def sentiment(text: str, threshold: float = 0.1) -> SentimentResult:
    """Polarity, subjectivity and a label (positive, negative or neutral).

    ``threshold`` is the absolute polarity below which the text is neutral.
    """
    score = _blob(text).sentiment
    if score.polarity > threshold:
        label = "positive"
    elif score.polarity < -threshold:
        label = "negative"
    else:
        label = "neutral"
    return SentimentResult(score.polarity, score.subjectivity, label)


def noun_phrases(text: str) -> List[str]:
    """Noun phrases of an English text (needs the TextBlob NLTK corpora)."""
    try:
        return [str(p) for p in _blob(text).noun_phrases]
    except LookupError as exc:  # TextBlob's MissingCorpusError subclasses it
        raise RuntimeError("NLTK corpora missing: run "
                           "`python -m textblob.download_corpora lite`") from exc
    except Exception as exc:  # pylint: disable=broad-exception-caught
        if type(exc).__name__ == "MissingCorpusError":
            raise RuntimeError("NLTK corpora missing: run "
                               "`python -m textblob.download_corpora lite`") from exc
        raise
