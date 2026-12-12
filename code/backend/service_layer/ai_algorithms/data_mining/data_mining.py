"""
Data mining: frequent itemsets, association rules and class-imbalance resampling.

- ``frequent_itemsets``: Apriori (Agrawal & Srikant 1994) or FP-Growth (Han et
  al. 2000) from mlxtend, on transactions given as lists of items;
- ``association_rules``: rules X -> Y with support, confidence, lift (and the
  rest of mlxtend's metrics), filtered by a minimum of one metric;
- ``resample``: balance classes with imbalanced-learn - oversampling
  (``smote``, ``adasyn``, ``borderline_smote``, ``random_over``), undersampling
  (``random_under``, ``tomek``, ``near_miss``) or both (``smote_tomek``, ``smote_enn``).
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,too-few-public-methods,invalid-name
# Estimators take hyper-parameters in the constructor; X, y, C follow scikit-learn.
from dataclasses import dataclass
from typing import Any, Iterable, List, Optional, Sequence, Tuple

import numpy as np

from .._optional import require

ITEMSET_ALGORITHMS = ("apriori", "fpgrowth")
RESAMPLERS = {
    "smote": ("imblearn.over_sampling", "SMOTE"),
    "adasyn": ("imblearn.over_sampling", "ADASYN"),
    "borderline_smote": ("imblearn.over_sampling", "BorderlineSMOTE"),
    "random_over": ("imblearn.over_sampling", "RandomOverSampler"),
    "random_under": ("imblearn.under_sampling", "RandomUnderSampler"),
    "tomek": ("imblearn.under_sampling", "TomekLinks"),
    "near_miss": ("imblearn.under_sampling", "NearMiss"),
    "smote_tomek": ("imblearn.combine", "SMOTETomek"),
    "smote_enn": ("imblearn.combine", "SMOTEENN"),
}


@dataclass
class AssociationRule:
    """One rule antecedent -> consequent with its main metrics."""
    antecedent: Tuple
    consequent: Tuple
    support: float
    confidence: float
    lift: float


def _one_hot(transactions: Sequence[Iterable[Any]]):
    """Transactions as a boolean DataFrame (one column per item)."""
    pandas = require("pandas")
    preprocessing = require("mlxtend.preprocessing", "mlxtend")
    encoder = preprocessing.TransactionEncoder()
    rows = [list(t) for t in transactions]
    return pandas.DataFrame(encoder.fit(rows).transform(rows), columns=encoder.columns_)


class DataMining:
    """Frequent pattern mining and resampling."""

    def frequent_itemsets(self, transactions: Sequence[Iterable[Any]], min_support: float = 0.1,
                          algorithm: str = "fpgrowth", max_len: Optional[int] = None):
        """DataFrame with ``support`` and ``itemsets`` (frozensets), most frequent first."""
        if algorithm not in ITEMSET_ALGORITHMS:
            raise ValueError(f"Unknown algorithm: {algorithm}; "
                             f"known: {', '.join(ITEMSET_ALGORITHMS)}")
        frequent = require("mlxtend.frequent_patterns", "mlxtend")
        mine = getattr(frequent, algorithm)
        result = mine(_one_hot(transactions), min_support=min_support, use_colnames=True,
                      max_len=max_len)
        return result.sort_values(["support", "itemsets"], ascending=[False, True],
                                  key=lambda c: c if c.name == "support" else c.map(len)
                                  ).reset_index(drop=True)

    def association_rules(self, transactions: Sequence[Iterable[Any]], min_support: float = 0.1,
                          metric: str = "confidence", min_threshold: float = 0.6,
                          algorithm: str = "fpgrowth") -> List[AssociationRule]:
        """Rules whose ``metric`` is at least ``min_threshold``, best lift first."""
        frequent = require("mlxtend.frequent_patterns", "mlxtend")
        itemsets = self.frequent_itemsets(transactions, min_support, algorithm)
        if itemsets.empty:
            return []
        rules = frequent.association_rules(itemsets, metric=metric, min_threshold=min_threshold,
                                           num_itemsets=len(transactions))
        out = [AssociationRule(tuple(sorted(r.antecedents, key=str)),
                               tuple(sorted(r.consequents, key=str)), float(r.support),
                               float(r.confidence), float(r.lift))
               for r in rules.itertuples()]
        return sorted(out, key=lambda r: (-r.lift, -r.confidence, str(r.antecedent)))

    def resample(self, X, y, method: str = "smote", random_state: Optional[int] = 0,
                 **kwargs) -> Tuple[np.ndarray, np.ndarray]:
        """Rebalanced (X, y); apply to training data only, never to the test set."""
        if method not in RESAMPLERS:
            raise ValueError(f"Unknown resampling method: {method}; known: {', '.join(RESAMPLERS)}")
        module, name = RESAMPLERS[method]
        cls = getattr(require(module, "imbalanced-learn"), name)
        if "random_state" in cls().get_params():
            kwargs.setdefault("random_state", random_state)
        X_res, y_res = cls(**kwargs).fit_resample(X, y)
        return np.asarray(X_res), np.asarray(y_res)
