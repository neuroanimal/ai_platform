"""
AI Algorithms - Comprehensive collection of AI algorithm wrappers
"""
from .unsupervised import UnsupervisedLearning, ClusterResult, DimensionReductionResult
from .supervised import (
    SupervisedLearning,
    SupervisedResult,
    RelevanceVectorClassifier,
    RelevanceVectorRegressor,
    DataSplit,
    CrossValidationResult,
    GridSearchResult,
)
from .time_series import TimeSeriesForecasting, ForecastResult
from .anomaly_detection import AnomalyDetection, AnomalyResult, ChangePointResult
from .explainable_ai import ExplainableAI, ExplanationResult, RuleResult, CausalResult
from .computer_vision import ComputerVision, FilterResult, FeatureResult, FlowResult
# Heavy libraries of the packages below (torch, transformers, diffusers, ...) are
# imported only when a method runs, so these imports are cheap.
from .text import (
    ZeroShotClassifier,
    FewShotClassifier,
    Translator,
    TextMining,
    LinguisticAnalyzer,
)
from .ocr import OCR, OCRResult
from .generative import ToyDDPM, DiffusionImageGenerator
from .evolutionary import GeneticAlgorithm, GAResult, crossover
from .deep_learning import (
    CNNClassifier,
    RNNClassifier,
    SimCLR,
    CLIPEncoder,
    TransferLearningClassifier,
    LoRATextClassifier,
)
from .algorithms import (
    greedy_forward_selection,
    knapsack_greedy,
    knapsack_dp,
    lcs,
    viterbi,
)
from .supervised import RosenblattPerceptron, sklearn_perceptron
from .knowledge import KnowledgeGraph, KnowledgeBase
from .reinforcement import QLearningAgent, DeepRLAgent
from .data_mining import DataMining, AssociationRule

__all__ = [
    # Unsupervised Learning
    'UnsupervisedLearning',
    'ClusterResult',
    'DimensionReductionResult',

    # Supervised Learning and model selection
    'SupervisedLearning',
    'SupervisedResult',
    'RelevanceVectorClassifier',
    'RelevanceVectorRegressor',
    'DataSplit',
    'CrossValidationResult',
    'GridSearchResult',

    # Time Series
    'TimeSeriesForecasting',
    'ForecastResult',

    # Anomaly Detection
    'AnomalyDetection',
    'AnomalyResult',
    'ChangePointResult',

    # Explainable AI
    'ExplainableAI',
    'ExplanationResult',
    'RuleResult',
    'CausalResult',

    # Computer Vision
    'ComputerVision',
    'FilterResult',
    'FeatureResult',
    'FlowResult',

    # Text: zero-/few-shot, translation, text mining, linguistic analysis
    'ZeroShotClassifier',
    'FewShotClassifier',
    'Translator',
    'TextMining',
    'LinguisticAnalyzer',

    # OCR / HTR
    'OCR',
    'OCRResult',

    # Generative (diffusion)
    'ToyDDPM',
    'DiffusionImageGenerator',

    # Evolutionary
    'GeneticAlgorithm',
    'GAResult',
    'crossover',

    # Deep learning
    'CNNClassifier',
    'RNNClassifier',
    'SimCLR',
    'CLIPEncoder',
    'TransferLearningClassifier',
    'LoRATextClassifier',

    # Greedy and dynamic programming
    'greedy_forward_selection',
    'knapsack_greedy',
    'knapsack_dp',
    'lcs',
    'viterbi',
    'RosenblattPerceptron',
    'sklearn_perceptron',

    # Knowledge representation
    'KnowledgeGraph',
    'KnowledgeBase',

    # Reinforcement learning
    'QLearningAgent',
    'DeepRLAgent',

    # Data mining
    'DataMining',
    'AssociationRule',
]