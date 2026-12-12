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

__all__ = [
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
]
