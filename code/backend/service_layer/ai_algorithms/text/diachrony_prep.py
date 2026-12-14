"""
Preparation of Polish texts for diachrony: spelling normalisation and lemmatisation.

- ``normalise_spelling(text)``: maps archaic spellings of the SAME word to the modern one
  (``potym`` -> ``potem``, ``mię`` -> ``mnie``, ``wszytko`` -> ``wszystko``, ``xiążę`` ->
  ``książę``, ``okazyją`` -> ``okazją``, ``czem`` -> ``czym``). The rules were written from the
  most frequent words of the 1500-1699 and 1880-1925 slices of the Wolne Lektury demo that
  Morfeusz 2 does not know (tag ``ign``), so each rule has a real example.
  Lexical archaisms (``tedy``, ``aleć``) are a different matter: replacing them would erase a
  real change of vocabulary, so they sit in ``LEXICAL_RULES``, used only with ``lexical=True``.
- ``lemmatise_texts(texts)``: every word is replaced by its Morfeusz 2 lemma, so ``państwa``
  and ``państwo`` count together. Morfeusz returns all readings of a form without ranking
  them, so the lemma is picked in this order: a candidate equal to the form itself (``ten``
  stays ``ten`` even when a rarer reading offers ``tenże``), then the corpus vote (the
  candidate shared by most, frequency weighted, forms wins), ties go to the alphabetically
  first. This is a
  heuristic, not a tagger; a form Morfeusz does not know stays as it is.

Limits: the rule table is not complete (a rare archaic form stays unchanged), and a rule is
a regular expression on whole words, so an unlucky modern word could match; the test
``test_diachrony_prep`` checks the known modern words. Needs ``morfeusz2`` for lemmas only.
"""
# pylint: disable=too-many-return-statements,too-few-public-methods
import re
from collections import Counter
from typing import Dict, List, Optional, Sequence, Tuple, Union

from .._optional import require
from .corpora import Corpus

WORD = re.compile(r"[^\W\d_]+", re.UNICODE)

# Whole word -> modern spelling of the same word (examples from the Wolne Lektury slices).
EXACT_RULES: Dict[str, str] = {
    "potym": "potem", "przedtym": "przedtem", "mię": "mnie", "nię": "nią",
    "barzo": "bardzo", "barziej": "bardziej", "naszy": "nasi", "polszcze": "polsce",
    "piniądze": "pieniądze", "piniędzy": "pieniędzy", "więtszą": "większą",
    "przyjachał": "przyjechał", "czassu": "czasu", "póko": "póki", "ojczyznie": "ojczyźnie",
    "będziem": "będziemy", "przyść": "przyjść", "znaleść": "znaleźć", "wziąść": "wziąć",
    "kompaniej": "kompanii", "religiej": "religii", "braciej": "braci", "kwestya": "kwestia",
    "poprostu": "po prostu", "wogóle": "w ogóle", "naprzykład": "na przykład",
    "przedewszystkiem": "przede wszystkim", "nakoniec": "na koniec", "nawpół": "na pół",
    "tembardziej": "tym bardziej", "mimowoli": "mimo woli", "odemnie": "ode mnie",
    "nademną": "nade mną", "przedemną": "przede mną", "zrana": "z rana", "codzień": "co dzień",
    "możnaby": "można by", "zaczem": "zatem",
    "jakiem": "jakim", "jakiemi": "jakimi", "jakiemś": "jakimś",
}
# Pattern -> replacement, tried in order on a whole lower-case word.
PATTERN_RULES: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"^wszyt"), "wszyst"),                  # wszytko, wszytkich
    (re.compile(r"^kożd"), "każd"),                     # kożdy
    (re.compile(r"^x(i[ąęa])"), r"ks\1"),               # xiążę, xięstwo, xiądz
    (re.compile(r"([czs])yjej$"), r"\1ji"),             # racyjej -> racji
    (re.compile(r"([rtl])ij(a|ą|ę|e|ach|ami)$"), r"\1i\2"),         # historija -> historia
    (re.compile(r"([czs])yj(a|ą|ę|e|ach|om|ami)$"), r"\1j\2"),      # okazyją -> okazją
    (re.compile(r"^(moj|twoj|swoj|nasz|jedn|wszystk)ę$"), r"\1ą"),  # moję -> moją
]
# Instrumental and locative of pronouns and adjectives written -em/-emi (1880-1925 slice):
# czem -> czym, takiem -> takim, któremi -> którymi.
_EM = re.compile(r"^(cz|przyt|pocz|tak|jedn|inn|któr|pewn|każd|cał|wszystk|sw|t|nasz)"
                 r"(i?)(emi|em)(ś?)$")
# Lexical archaisms: a different word, not a different spelling. Off by default.
LEXICAL_RULES: Dict[str, str] = {"tedy": "więc", "aleć": "ale", "wmmpan": "pan",
                                 "wmmpana": "pana", "jmość": "pan", "jmości": "pana"}
# Modern words that a pattern could touch; they are returned unchanged.
PROTECTED = frozenset("kryje wyje zyje czemu czego tego temu tym wszystkim".split())


def _normalise_word(word: str, lexical: bool) -> str:
    """The modern spelling of one lower-case word, or the word itself."""
    if word in PROTECTED:
        return word
    if lexical and word in LEXICAL_RULES:
        return LEXICAL_RULES[word]
    if word in EXACT_RULES:
        return EXACT_RULES[word]
    match = _EM.match(word)
    if match:
        stem, soft, ending, enclitic = match.groups()
        plural = ending == "emi"
        if soft:
            return stem + "i" + ("mi" if plural else "m") + enclitic
        return stem + ("ymi" if plural else "ym") + enclitic
    for pattern, replacement in PATTERN_RULES:
        if pattern.search(word):
            return pattern.sub(replacement, word)
    return word


def normalise_spelling(text: str, lexical: bool = False) -> str:
    """``text`` lower-cased with archaic spellings replaced by modern ones.

    ``lexical=True`` also replaces archaic words (``tedy``, ``aleć``) by modern ones.
    """
    return WORD.sub(lambda m: _normalise_word(m.group(0).lower(), lexical), text)


class Lemmatizer:
    """Morfeusz 2 lemmas with a corpus vote for ambiguous forms (see module docstring)."""

    def __init__(self, texts: Sequence[str]):
        morfeusz = require("morfeusz2", "morfeusz2").Morfeusz()
        counts: Counter = Counter()
        for text in texts:
            counts.update(m.group(0).lower() for m in WORD.finditer(text))
        candidates: Dict[str, List[str]] = {}
        votes: Counter = Counter()
        for form, n in counts.items():
            lemmas = set()
            for _a, _b, (_f, lemma, tag, _n, _l) in morfeusz.analyse(form):
                if tag != "ign":
                    lemmas.add(lemma.split(":")[0].lower())
            candidates[form] = sorted(lemmas)
            for lemma in lemmas:
                votes[lemma] += n
        self.lemma: Dict[str, str] = {
            form: (max(lemmas, key=lambda x, f=form: (x == f, votes[x], [-ord(c) for c in x]))
                   if lemmas else form)
            for form, lemmas in candidates.items()}

    def __call__(self, text: str) -> str:
        """``text`` with every word replaced by its lemma."""
        return WORD.sub(lambda m: self.lemma.get(m.group(0).lower(), m.group(0).lower()), text)


def lemmatise_texts(texts: Union[Sequence[str], Corpus],
                    reference: Optional[Union[Sequence[str], Corpus]] = None) -> List[str]:
    """Lemmatised copy of ``texts``; ``reference`` (default ``texts``) provides the votes.

    ``texts`` and ``reference`` may be a ``Corpus`` as well as a list of strings.
    """
    texts = texts.texts() if isinstance(texts, Corpus) else texts
    if isinstance(reference, Corpus):
        reference = reference.texts()
    lemmatizer = Lemmatizer(reference if reference is not None else texts)
    return [lemmatizer(t) for t in texts]
