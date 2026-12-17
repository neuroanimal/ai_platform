"""
Detection and anonymisation of personal data (PII) with Presidio, English and Polish.

``PIIDetector`` uses spaCy ``en_core_web_lg`` (English) and ``pl_core_news_md``
(Polish) as NLP engines, Presidio's predefined recognizers (e-mail, credit card,
IP, ...) and custom Polish recognizers whose matches are validated by checksum:

- PESEL (11 digits, weighted checksum), NIP (10 digits, mod 11),
- REGON (9 or 14 digits, mod 11), Polish IBAN (PL + 26 digits, mod 97),
- Polish phone numbers (9 digits, optional +48 / 0048, mobile and landline prefixes).

A match whose checksum fails is dropped, not reported with a low score.
``anonymize`` replaces, masks or hashes the detected spans.
"""
# pylint: disable=too-few-public-methods,too-many-arguments,too-many-positional-arguments
import re
from dataclasses import dataclass
from typing import Dict, List, Optional

from .._optional import require

LANGUAGES = ("en", "pl")
OPERATORS = ("replace", "mask", "hash")
SPACY_MODELS = {"en": "en_core_web_lg", "pl": "pl_core_news_md"}
# Polish spaCy models use their own NER labels; without this map Presidio ignores them.
NER_MAPPING = {
    "PERSON": "PERSON", "PER": "PERSON", "persName": "PERSON",
    "LOC": "LOCATION", "GPE": "LOCATION", "placeName": "LOCATION", "geogName": "LOCATION",
    "ORG": "ORGANIZATION", "orgName": "ORGANIZATION",
}


def _digits(value: str) -> str:
    """Keep the digits of ``value`` (drops spaces, dashes and the +48 sign)."""
    return re.sub(r"\D", "", value)


def _weighted_sum(digits: str, weights: List[int]) -> int:
    """Sum of digit * weight over the length of ``weights``."""
    return sum(int(d) * w for d, w in zip(digits, weights))


def valid_pesel(value: str) -> bool:
    """PESEL: 11 digits, check digit = (10 - weighted sum mod 10) mod 10."""
    digits = _digits(value)
    if len(digits) != 11:
        return False
    weights = [1, 3, 7, 9, 1, 3, 7, 9, 1, 3]
    return (10 - _weighted_sum(digits, weights) % 10) % 10 == int(digits[10])


def valid_nip(value: str) -> bool:
    """NIP: 10 digits, weighted sum mod 11 equals the last digit (10 is invalid)."""
    digits = _digits(value)
    if len(digits) != 10:
        return False
    check = _weighted_sum(digits, [6, 5, 7, 2, 3, 4, 5, 6, 7]) % 11
    return check != 10 and check == int(digits[9])


def valid_regon(value: str) -> bool:
    """REGON: 9 digits (weights 8..7) or 14 digits (weights 2,4,8,5,0,9,7,3,6,1,2,4,8)."""
    digits = _digits(value)
    if len(digits) == 9:
        weights = [8, 9, 2, 3, 4, 5, 6, 7]
    elif len(digits) == 14:
        weights = [2, 4, 8, 5, 0, 9, 7, 3, 6, 1, 2, 4, 8]
    else:
        return False
    check = _weighted_sum(digits, weights) % 11 % 10
    if check != int(digits[-1]):
        return False
    return len(digits) == 9 or valid_regon(digits[:9])


def valid_iban_pl(value: str) -> bool:
    """Polish IBAN: ``PL`` (optional) + 26 digits, ISO 7064 mod 97 equals 1."""
    compact = re.sub(r"\s", "", value).upper()
    if compact.startswith("PL"):
        compact = compact[2:]
    if not re.fullmatch(r"\d{26}", compact):
        return False
    return int(compact[2:] + "2521" + compact[:2]) % 97 == 1


# Polish number plan (national 9 digits). Mobile: first two digits; landline: area code.
MOBILE_PREFIXES = frozenset({"45", "50", "51", "53", "57", "60", "66", "69", "72", "73",
                             "78", "79", "88"})
LANDLINE_AREA_CODES = frozenset({
    "12", "13", "14", "15", "16", "17", "18", "22", "23", "24", "25", "29", "32", "33",
    "34", "41", "42", "43", "44", "46", "48", "52", "54", "55", "56", "58", "59", "61",
    "62", "63", "65", "67", "68", "71", "74", "75", "76", "77", "81", "82", "83", "84",
    "85", "86", "87", "89", "91", "94", "95"})
SPECIAL_PREFIXES = frozenset({"800", "801", "700", "701", "702", "703", "704"})


def valid_phone_pl(value: str) -> bool:
    """Polish phone: 9 national digits that fit the number plan (no checksum exists).

    The number must start with a mobile prefix (45, 50, 51, 53, 57, 60, 66, 69, 72, 73,
    78, 79, 88), a landline area code (12 ... 95) or a toll-free / premium prefix
    (800, 801, 70x). Anything else (e.g. 10x, 19x, 20x, 90x) is not a number.
    """
    digits = _digits(value)
    for prefix in ("0048", "48"):
        if digits.startswith(prefix) and len(digits) == len(prefix) + 9:
            digits = digits[len(prefix):]
            break
    if len(digits) != 9:
        return False
    return (digits[:2] in MOBILE_PREFIXES or digits[:2] in LANDLINE_AREA_CODES
            or digits[:3] in SPECIAL_PREFIXES)


# entity -> (regex, validator, score). Context-free numbers score 0.85 after a
# passed checksum; a phone number has no checksum, so it scores lower.
POLISH_ENTITIES = {
    "PL_PESEL": (r"(?<!\d)\d{11}(?!\d)", valid_pesel, 0.9),
    "PL_NIP": (r"(?<![\d-])(?:\d{10}|\d{3}-\d{3}-\d{2}-\d{2}|\d{3}-\d{2}-\d{2}-\d{3})(?![\d-])",
               valid_nip, 0.85),
    "PL_REGON": (r"(?<!\d)(?:\d{14}|\d{9})(?!\d)", valid_regon, 0.8),
    "PL_IBAN": (r"(?<![\w])(?:PL)?\s?\d{2}(?:\s?\d{4}){6}(?!\d)", valid_iban_pl, 0.95),
    "PL_PHONE_NUMBER": (r"(?<![\d-])(?:(?:\+|00)48[ -]?)?(?:\d{3}[ -]?\d{3}[ -]?\d{3}"
                        r"|\d{2}[ -]?\d{3}[ -]?\d{2}[ -]?\d{2})(?![\d-])",
                        valid_phone_pl, 0.6),
}


@dataclass
class PIIFinding:
    """One detected span of personal data."""
    entity_type: str
    start: int
    end: int
    score: float
    text: str


def merge_overlapping_findings(findings: List[PIIFinding]) -> List[PIIFinding]:
    """Keep the best of every group of overlapping findings (higher score, then longer span)."""
    kept: List[PIIFinding] = []
    for finding in sorted(findings, key=lambda f: (-f.score, -(f.end - f.start), f.start)):
        if all(finding.end <= other.start or finding.start >= other.end for other in kept):
            kept.append(finding)
    return sorted(kept, key=lambda f: (f.start, -f.end))


class PIIDetector:
    """Presidio-based PII detector and anonymiser for English and Polish."""

    def __init__(self, languages=LANGUAGES, score_threshold: float = 0.4):
        """Build the analyzer; spaCy models are loaded here (a few seconds)."""
        analyzer_mod = require("presidio_analyzer", "presidio-analyzer")
        anonymizer_mod = require("presidio_anonymizer", "presidio-anonymizer")
        nlp_mod = require("presidio_analyzer.nlp_engine")
        self.languages = tuple(languages)
        self.score_threshold = score_threshold
        nlp_engine = nlp_mod.NlpEngineProvider(nlp_configuration={
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": lang, "model_name": SPACY_MODELS[lang]}
                       for lang in self.languages],
            "ner_model_configuration": {
                "model_to_presidio_entity_mapping": NER_MAPPING,
                "labels_to_ignore": ["O", "DATE", "TIME", "CARDINAL", "ORDINAL", "MONEY",
                                     "PERCENT", "QUANTITY", "NORP", "FAC", "PRODUCT",
                                     "EVENT", "WORK_OF_ART", "LAW", "LANGUAGE"],
            },
        }).create_engine()
        registry = analyzer_mod.RecognizerRegistry(supported_languages=list(self.languages))
        registry.load_predefined_recognizers(languages=list(self.languages),
                                             nlp_engine=nlp_engine)
        for lang in self.languages:
            for entity, (regex, validator, score) in POLISH_ENTITIES.items():
                registry.add_recognizer(self._recognizer(analyzer_mod, entity, regex,
                                                         validator, score, lang))
        self._analyzer = analyzer_mod.AnalyzerEngine(
            nlp_engine=nlp_engine, registry=registry,
            supported_languages=list(self.languages))
        self._anonymizer = anonymizer_mod.AnonymizerEngine()
        self._operator_config = anonymizer_mod.entities.OperatorConfig

    @staticmethod
    def _recognizer(analyzer_mod, entity: str, regex: str, validator, score: float, lang: str):
        """PatternRecognizer whose regex matches are accepted only if ``validator`` is true."""
        class _Checked(analyzer_mod.PatternRecognizer):
            """Pattern recognizer with a checksum validation of each match."""

            def validate_result(self, pattern_text: str):
                """True keeps the match, False drops it (score 0)."""
                return validator(pattern_text)

        return _Checked(supported_entity=entity,
                        patterns=[analyzer_mod.Pattern(entity.lower(), regex, score)],
                        supported_language=lang, name=f"{entity}_{lang}_recognizer")

    def detect(self, text: str, language: str = "en",
               entities: Optional[List[str]] = None,
               merge_overlaps: bool = False) -> List[PIIFinding]:
        """Return the PII spans of ``text``, in text order. Failed checksums are dropped.

        With ``merge_overlaps`` a span overlapping a better one (higher score, then longer)
        is dropped, so one phone number is reported once instead of by two recognizers.
        """
        if language not in self.languages:
            raise ValueError(f"language must be one of {self.languages}, got {language!r}")
        results = self._analyzer.analyze(text=text, language=language, entities=entities,
                                         score_threshold=self.score_threshold)
        findings = [PIIFinding(r.entity_type, r.start, r.end, r.score, text[r.start:r.end])
                    for r in results if r.score > 0]
        if merge_overlaps:
            findings = merge_overlapping_findings(findings)
        return sorted(findings, key=lambda f: (f.start, -f.end))

    def anonymize(self, text: str, language: str = "en", operator: str = "replace",
                  entities: Optional[List[str]] = None) -> str:
        """Replace (``<ENTITY>``), mask (``*``) or hash (SHA-256) every detected span."""
        if operator not in OPERATORS:
            raise ValueError(f"operator must be one of {OPERATORS}, got {operator!r}")
        if language not in self.languages:
            raise ValueError(f"language must be one of {self.languages}, got {language!r}")
        results = self._analyzer.analyze(text=text, language=language, entities=entities,
                                         score_threshold=self.score_threshold)
        results = [r for r in results if r.score > 0]
        params: Dict[str, dict] = {
            "replace": {"new_value": None},  # None -> Presidio default "<ENTITY_TYPE>"
            "mask": {"masking_char": "*", "chars_to_mask": 100, "from_end": False},
            "hash": {"hash_type": "sha256"},
        }
        if operator == "replace":
            config = {"DEFAULT": self._operator_config("replace")}
        else:
            config = {"DEFAULT": self._operator_config(operator, params[operator])}
        return self._anonymizer.anonymize(text=text, analyzer_results=results,
                                          operators=config).text
