"""
Bootstrap over documents for the semantic-change ranking, and a genre baseline.

``diachrony_stability`` varies the training seed on one fixed corpus, so it measures the noise
of word2vec only. Here every replicate draws the documents of each slice again, with
replacement, and trains again (with its own seed), so the spread also contains the sampling
noise: another set of texts of the same kind would give another ranking.

``bootstrap_semantic_change(slices, pairs)`` returns, for every pair ``(a, b)``, a
``BootstrapReport``: per word the mean and standard deviation of its rank (rank 1 = largest
change), the mean distance and the share of replicates in which it was in the top ``top_n``;
plus ``top_overlap`` (mean Jaccard overlap of the replicate top lists) and
``rank_correlation`` (mean Spearman correlation of the ranks of the words common to two
replicates). ``groups`` makes the resampling unit larger than a document (for instance a
book), which is the stricter test, because paragraphs of one book are not independent.

A genre baseline is the same call on two *genres of one period*: whatever "change" that
shows is not language change. ``beyond_baseline(report, baselines)`` keeps the stable words
of a transition that are not stable (or are far lower ranked) in any baseline.
"""
# pylint: disable=too-many-arguments,too-many-positional-arguments,too-many-locals
import math
from dataclasses import dataclass, field
from itertools import combinations
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from .diachrony import Diachrony


@dataclass
class BootstrapWord:
    """One word's change score over all bootstrap replicates."""
    word: str
    mean_rank: float
    std_rank: float
    mean_distance: float
    share_in_top: float
    stable: bool


@dataclass
class BootstrapReport:
    """Result for one pair of slices."""
    pair: Tuple[str, str]
    n_boot: int
    top_n: int
    min_share: float
    top_overlap: float
    rank_correlation: float
    words: List[BootstrapWord] = field(default_factory=list)

    @property
    def stable_words(self) -> List[BootstrapWord]:
        """Words in the top ``top_n`` in at least ``min_share`` of the replicates."""
        return [w for w in self.words if w.stable]


def _resample(texts: Sequence[str], groups: Optional[Sequence], rng) -> List[str]:
    """Documents drawn with replacement; whole groups when ``groups`` is given."""
    if groups is None:
        return [texts[i] for i in rng.integers(0, len(texts), len(texts))]
    members: Dict = {}
    for text, group in zip(texts, groups):
        members.setdefault(group, []).append(text)
    keys = list(members)
    out: List[str] = []
    for i in rng.integers(0, len(keys), len(keys)):
        out.extend(members[keys[i]])
    return out


def _spearman(rank_a: Dict[str, int], rank_b: Dict[str, int]) -> float:
    """Spearman correlation of two rankings over their common words."""
    common = sorted(set(rank_a) & set(rank_b))
    if len(common) < 3:
        return float("nan")
    x = np.argsort(np.argsort([rank_a[w] for w in common]))
    y = np.argsort(np.argsort([rank_b[w] for w in common]))
    return float(np.corrcoef(x, y)[0, 1])


def bootstrap_semantic_change(slices: Dict[str, Sequence[str]],
                              pairs: Sequence[Tuple[str, str]], n_boot: int = 20,
                              top_n: int = 30, min_share: float = 0.8, seed: int = 0,
                              groups: Optional[Dict[str, Sequence]] = None,
                              anchors: int = 1000, **diachrony_args
                              ) -> Dict[Tuple[str, str], BootstrapReport]:
    """Resample the documents ``n_boot`` times, train, rank, and combine the rankings."""
    rng = np.random.default_rng(seed)
    needed = sorted({label for pair in pairs for label in pair}, key=list(slices).index)
    ranks: Dict[Tuple[str, str], List[Dict[str, int]]] = {p: [] for p in pairs}
    dists: Dict[Tuple[str, str], List[Dict[str, float]]] = {p: [] for p in pairs}
    for rep in range(n_boot):
        sample = {label: _resample(slices[label], (groups or {}).get(label), rng)
                  for label in needed}
        dia = Diachrony(seed=seed * 1000 + rep, **diachrony_args).fit(sample)
        for pair in pairs:
            full = dia.semantic_change(*pair, top_n=10 ** 9, anchors=anchors)
            ranks[pair].append({c.word: i for i, c in enumerate(full, start=1)})
            dists[pair].append({c.word: c.distance for c in full})
    result = {}
    for pair in pairs:
        runs = ranks[pair]
        tops = [{w for w, r in run.items() if r <= top_n} for run in runs]
        jac = [len(x & y) / len(x | y) for x, y in combinations(tops, 2)] or [1.0]
        rho = [_spearman(x, y) for x, y in combinations(runs, 2)]
        rho = [r for r in rho if not math.isnan(r)] or [float("nan")]
        words = []
        for word in set().union(*runs):
            got = [run[word] for run in runs if word in run]
            if len(got) < n_boot * min_share:
                continue
            share = sum(1 for r in got if r <= top_n) / n_boot
            words.append(BootstrapWord(
                word, float(np.mean(got)), float(np.std(got)),
                float(np.mean([d[word] for d in dists[pair] if word in d])),
                share, share >= min_share))
        words.sort(key=lambda w: w.mean_rank)
        result[pair] = BootstrapReport(pair, n_boot, top_n, min_share, float(np.mean(jac)),
                                       float(np.mean(rho)), words)
    return result


def beyond_baseline(report: BootstrapReport,
                    baselines: Sequence[BootstrapReport]) -> List[BootstrapWord]:
    """Stable words of ``report`` that no baseline reproduces in its own top list."""
    blocked = set()
    for base in baselines:
        blocked |= {w.word for w in base.words if w.mean_rank <= report.top_n}
    return [w for w in report.stable_words if w.word not in blocked]
