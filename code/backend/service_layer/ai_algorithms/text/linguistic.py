"""
Linguistic analysis of the language system with spaCy and Morfeusz 2.

- ``spacy_analyze``: sentences, tokens with lemma, part of speech (UPOS), tag,
  morphological features and dependency relation, and named entities.
  Installed models: ``pl_core_news_sm``, ``pl_core_news_md``, ``en_core_web_sm``.
- ``morfeusz_analyze``: Morfeusz 2, the morphological analyser of Polish -
  every interpretation of every segment (lemma and NKJP tag), i.e. ambiguity
  is kept, unlike a tagger that picks one reading.

The NLP provider contract of ``ai_platform.common.nlp`` (Stanza) is the
structured, layered interface; this module is a lightweight direct route to
the same kind of analysis with other engines.
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List

from .._optional import require

DEFAULT_SPACY_MODELS = {"pl": "pl_core_news_sm", "en": "en_core_web_sm"}


@dataclass
class LinguisticAnalysis:
    """Result of one analysis: sentences, tokens and entities as plain dicts."""
    sentences: List[str]
    tokens: List[Dict[str, Any]]
    entities: List[Dict[str, Any]] = field(default_factory=list)


class LinguisticAnalyzer:
    """spaCy and Morfeusz 2 analysis; models are loaded once and cached."""

    def __init__(self):
        self._spacy: Dict[str, Any] = {}
        self._morfeusz = None

    def spacy_analyze(self, text: str, language: str = "pl",
                      model: str = "") -> LinguisticAnalysis:
        """Sentence split, lemmas, POS, morphology, dependencies and entities."""
        name = model or DEFAULT_SPACY_MODELS.get(language, "")
        if not name:
            raise ValueError(f"no default spaCy model for language {language!r}; pass model=")
        if name not in self._spacy:
            spacy = require("spacy")
            try:
                self._spacy[name] = spacy.load(name)
            except OSError as exc:
                raise ImportError(f"spaCy model {name} required "
                                  f"(python -m spacy download {name})") from exc
        doc = self._spacy[name](text)
        tokens = [{"text": t.text, "lemma": t.lemma_, "pos": t.pos_, "tag": t.tag_,
                   "morph": str(t.morph), "dep": t.dep_, "head": t.head.i, "index": t.i}
                  for t in doc]
        entities = [{"text": e.text, "label": e.label_, "start": e.start_char,
                     "end": e.end_char} for e in doc.ents]
        return LinguisticAnalysis([s.text for s in doc.sents], tokens, entities)

    def morfeusz_analyze(self, text: str) -> List[Dict[str, Any]]:
        """Every Morfeusz 2 interpretation: segment graph nodes, form, lemma, tag."""
        if self._morfeusz is None:
            morfeusz2 = require("morfeusz2")
            self._morfeusz = morfeusz2.Morfeusz(expand_tags=False)
        result = []
        for start, end, (form, lemma, tag, labels, qualifiers) in self._morfeusz.analyse(text):
            result.append({"start": start, "end": end, "form": form,
                           "lemma": lemma.split(":")[0], "lemma_raw": lemma, "tag": tag,
                           "pos": tag.split(":")[0], "labels": list(labels),
                           "qualifiers": list(qualifiers)})
        return result

    def morfeusz_lemmas(self, word: str) -> List[str]:
        """Distinct lemmas Morfeusz gives for one word (its lexical ambiguity)."""
        lemmas = []
        for item in self.morfeusz_analyze(word):
            if item["lemma"] not in lemmas and item["pos"] != "ign":
                lemmas.append(item["lemma"])
        return lemmas
