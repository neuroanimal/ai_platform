"""
Stability of the semantic-change ranking over several training seeds.

word2vec on small slices is noisy: a different seed moves the distances and the order of the
top words. ``stable_semantic_change`` trains the model once per seed, ranks ALL shared words
in each run (rank 1 = largest change), and reports for every word the mean rank, the standard
deviation of the rank, the mean distance and in how many seeds the word was in the top
``top_n``. A word is *stable* when it is in the top ``top_n`` in at least ``min_seeds`` runs
(default: every run). ``top_overlap`` gives the mean Jaccard overlap of the per-seed top
lists, the one number that says how far the plain single-seed ranking can be trusted.

The seeds change the training only; the corpus is the same. It therefore measures noise of
the method, not whether another sample of the language would give the same result (a
bootstrap over documents would; it is left open).
"""
# pylint: disable=too-many-arguments,too-many-positional-arguments
from dataclasses import dataclass, field
from itertools import combinations
from typing import Dict, List, Optional, Sequence

import numpy as np

from .diachrony import Diachrony


@dataclass
class StableWordChange:
    """One word's change score over all seeds."""
    word: str
    mean_rank: float
    std_rank: float
    mean_distance: float
    std_distance: float
    seeds_in_top: int
    stable: bool


@dataclass
class StabilityReport:
    """Result of ``stable_semantic_change``: words by mean rank, plus overlap figures."""
    seeds: List[int]
    top_n: int
    min_seeds: int
    top_overlap: float
    words: List[StableWordChange] = field(default_factory=list)

    @property
    def stable_words(self) -> List[StableWordChange]:
        """Only the stable words, best mean rank first."""
        return [w for w in self.words if w.stable]


def stable_semantic_change(slices: Dict[str, Sequence[str]], a: str, b: str,
                           seeds: Sequence[int] = (0, 1, 2, 3, 4), top_n: int = 30,
                           min_seeds: Optional[int] = None, anchors: int = 1000,
                           **diachrony_args) -> StabilityReport:
    """Train ``Diachrony`` once per seed and combine the rankings of ``a`` against ``b``."""
    need = len(seeds) if min_seeds is None else min_seeds
    ranks: Dict[str, List[int]] = {}
    dists: Dict[str, List[float]] = {}
    tops: List[set] = []
    for seed in seeds:
        dia = Diachrony(seed=seed, **diachrony_args).fit(slices)
        full = dia.semantic_change(a, b, top_n=10 ** 9, anchors=anchors)
        for rank, change in enumerate(full, start=1):
            ranks.setdefault(change.word, []).append(rank)
            dists.setdefault(change.word, []).append(change.distance)
        tops.append({c.word for c in full[:top_n]})
    pairs = [len(x & y) / len(x | y) for x, y in combinations(tops, 2)] or [1.0]
    words = []
    for word, rank_list in ranks.items():
        if len(rank_list) < len(seeds):
            continue
        in_top = sum(1 for r in rank_list if r <= top_n)
        words.append(StableWordChange(
            word, float(np.mean(rank_list)), float(np.std(rank_list)),
            float(np.mean(dists[word])), float(np.std(dists[word])), in_top, in_top >= need))
    words.sort(key=lambda w: w.mean_rank)
    return StabilityReport(list(seeds), top_n, need, float(np.mean(pairs)), words)
