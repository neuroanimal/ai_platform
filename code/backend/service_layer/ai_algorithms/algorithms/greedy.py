"""
Greedy algorithms: forward feature selection and the greedy knapsack.

A greedy algorithm takes the locally best step at every stage and never
revisits it. That is optimal for some problems (activity selection, Huffman)
and only an approximation for others: ``knapsack_greedy`` can be arbitrarily
far from the optimum of the 0/1 knapsack that ``knapsack_dp`` solves exactly.
"""
# pylint: disable=invalid-name,too-many-positional-arguments
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence

import numpy as np


@dataclass
class GreedySelectionResult:
    """Features chosen in order, with the score after each addition."""
    selected: List[int]
    scores: List[float] = field(default_factory=list)


def greedy_forward_selection(X, y, n_features: Optional[int] = None, estimator=None,
                             cv: int = 3, min_gain: float = 0.0,
                             scorer: Optional[Callable] = None) -> GreedySelectionResult:
    """Add, one at a time, the feature that raises the cross-validated score the most.

    Stops after ``n_features`` features (default: all) or when the best
    addition gains less than ``min_gain``. ``estimator`` defaults to logistic
    regression; ``scorer(estimator, X, y)`` replaces cross-validated accuracy.
    """
    from sklearn.base import clone  # pylint: disable=import-outside-toplevel
    from sklearn.linear_model import LogisticRegression  # pylint: disable=import-outside-toplevel
    from sklearn.model_selection import cross_val_score  # pylint: disable=import-outside-toplevel

    X = np.asarray(X)
    estimator = estimator if estimator is not None else LogisticRegression(max_iter=1000)
    limit = X.shape[1] if n_features is None else min(n_features, X.shape[1])

    def evaluate(columns: Sequence[int]) -> float:
        """Cross-validated score of the model on the given columns."""
        if scorer is not None:
            return float(scorer(clone(estimator), X[:, columns], y))
        return float(cross_val_score(clone(estimator), X[:, columns], y, cv=cv).mean())

    selected: List[int] = []
    scores: List[float] = []
    best_so_far = -np.inf
    while len(selected) < limit:
        candidates = [(evaluate(selected + [j]), j) for j in range(X.shape[1]) if j not in selected]
        score, j = max(candidates, key=lambda item: (item[0], -item[1]))
        if selected and score - best_so_far < min_gain:
            break
        selected.append(j)
        scores.append(score)
        best_so_far = score
    return GreedySelectionResult(selected, scores)


def knapsack_greedy(values: Sequence[float], weights: Sequence[float], capacity: float):
    """Greedy 0/1 knapsack by value density; returns ``(total_value, chosen_indices)``.

    Items are taken in order of value / weight while they still fit. Not
    optimal in general (compare ``knapsack_dp``).
    """
    order = sorted(range(len(values)), key=lambda i: values[i] / weights[i], reverse=True)
    chosen, total, left = [], 0.0, capacity
    for i in order:
        if weights[i] <= left:
            chosen.append(i)
            total += values[i]
            left -= weights[i]
    return total, sorted(chosen)
