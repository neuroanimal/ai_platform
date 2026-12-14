"""
Text algorithms: zero-shot and few-shot classification, machine translation,
text mining and linguistic analysis. Heavy libraries load on first use.
"""
from .zero_shot import ZeroShotClassifier, ZeroShotResult
from .few_shot import FewShotClassifier
from .translation import Translator
from .text_mining import TextMining, TopicModelResult, tokenize
from .linguistic import LinguisticAnalyzer, LinguisticAnalysis
from .documents import to_markdown
from .pii import PIIDetector, PIIFinding
from .web import WebText, extract_text, fetch_text
from .english_sentiment import SentimentResult, sentiment, noun_phrases
from .diachrony import Diachrony, split_by_period, WordChange, FrequencyChange
from .diachrony_prep import normalise_spelling, lemmatise_texts, Lemmatizer
from .diachrony_stability import stable_semantic_change, StabilityReport, StableWordChange
from .diachrony_bootstrap import (bootstrap_semantic_change, beyond_baseline, BootstrapReport,
                                  BootstrapWord)
from .corpora import (Corpus, Document, from_huggingface, from_wikipedia, from_folder,
                      from_sjp, SJP_SOURCES)

__all__ = [
    'Diachrony',
    'normalise_spelling',
    'lemmatise_texts',
    'Lemmatizer',
    'stable_semantic_change',
    'bootstrap_semantic_change',
    'beyond_baseline',
    'BootstrapReport',
    'BootstrapWord',
    'StabilityReport',
    'StableWordChange',
    'split_by_period',
    'WordChange',
    'FrequencyChange',
    'ZeroShotClassifier',
    'ZeroShotResult',
    'FewShotClassifier',
    'Translator',
    'TextMining',
    'TopicModelResult',
    'tokenize',
    'LinguisticAnalyzer',
    'LinguisticAnalysis',
    'to_markdown',
    'PIIDetector',
    'PIIFinding',
    'WebText',
    'extract_text',
    'fetch_text',
    'SentimentResult',
    'sentiment',
    'noun_phrases',
    'Corpus',
    'Document',
    'from_huggingface',
    'from_wikipedia',
    'from_folder',
    'from_sjp',
    'SJP_SOURCES',
]
