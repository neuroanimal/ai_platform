"""
Supervised Learning Algorithms and model selection
"""
from .supervised_learning import SupervisedLearning, SupervisedResult
from .perceptron import RosenblattPerceptron, sklearn_perceptron
from .rvm import RelevanceVectorClassifier, RelevanceVectorRegressor
from .model_selection import (
    CV_METHODS,
    CrossValidationResult,
    DataSplit,
    GridSearchResult,
    cross_validate_model,
    cross_validation_splits,
    grid_search,
    make_cv,
    optuna_search,
    smac_search,
    train_validation_test_split,
)

__all__ = [
    'SupervisedLearning',
    'SupervisedResult',
    'RelevanceVectorClassifier',
    'RelevanceVectorRegressor',
    'RosenblattPerceptron',
    'sklearn_perceptron',
    'CV_METHODS',
    'CrossValidationResult',
    'DataSplit',
    'GridSearchResult',
    'cross_validate_model',
    'cross_validation_splits',
    'grid_search',
    'make_cv',
    'optuna_search',
    'smac_search',
    'train_validation_test_split',
]
