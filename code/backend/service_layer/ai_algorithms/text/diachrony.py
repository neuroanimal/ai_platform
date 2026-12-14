"""
Diachronic analysis, a first slice: how the use of words changes between time slices.

- ``split_by_period(corpus, edges)``: cut a ``Corpus`` into slices by the year of the
  ``date`` metadata (ISO ``YYYY...``); ``edges=[1800, 1900, 2000]`` gives 1800-1899
  and 1900-1999. Documents without a parsable date are reported, not guessed.
- ``Diachrony.fit(slices)``: one word2vec model per slice (``TextMining.train_word2vec``).
- ``Diachrony.semantic_change(a, b)``: the space of slice ``b`` is rotated onto the space
  of slice ``a`` with orthogonal Procrustes on the shared frequent words, then the words
  are ranked by cosine distance between their two vectors (largest change first).
  ``consecutive_change()`` does it for every pair of neighbouring slices. An optional
  trimmed refit (``trim_rounds``) drops badly fitting anchors; it is off by default.
- ``Diachrony.frequency_change(a, b)``: relative frequency per million tokens in both
  slices, log2 ratio (add-0.5 smoothed) and the log-likelihood (G2) test of a 2x2 table,
  with p-value.

Limits, stated honestly: word2vec on small slices is noisy (a different seed moves
distances), so the ranking is evidence to inspect, not a verdict; rare words are
excluded by ``min_count``; spelling is not normalised, so a changed spelling shows up
as two different words (see TODO.md, "Diachrony"). Needs gensim and scipy.
"""
# pylint: disable=too-many-arguments,too-many-positional-arguments,too-many-instance-attributes
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

from .._optional import require
from .corpora import Corpus
from .text_mining import TextMining


@dataclass
class WordChange:
    """One word with its change score between two slices."""
    word: str
    distance: float
    count_a: int
    count_b: int


@dataclass
class FrequencyChange:
    """Frequency change of one word between two slices."""
    word: str
    count_a: int
    count_b: int
    per_million_a: float
    per_million_b: float
    log2_ratio: float
    g2: float
    p_value: float


@dataclass
class SliceReport:
    """Slices made by ``split_by_period``: texts per label, and documents left out."""
    slices: Dict[str, List[str]] = field(default_factory=dict)
    skipped: List[str] = field(default_factory=list)


def _year(value: Any) -> Optional[int]:
    """Year from a date value such as ``1888-05-01`` or ``1888``, else None."""
    text = str(value or "").strip()
    if len(text) >= 4 and text[:4].isdigit():
        return int(text[:4])
    return None


def split_by_period(corpus: Corpus, edges: Sequence[int]) -> SliceReport:
    """Texts of ``corpus`` grouped into ``[edge_i, edge_i+1)`` year ranges.

    The label of a slice is ``"<from>-<to - 1>"``. Documents outside the edges or
    without a date go to ``skipped`` (their ids).
    """
    edges = sorted(edges)
    report = SliceReport()
    for low, high in zip(edges, edges[1:]):
        report.slices[f"{low}-{high - 1}"] = []
    for doc in corpus:
        year = _year(doc.metadata.get("date"))
        label = None
        if year is not None:
            for low, high in zip(edges, edges[1:]):
                if low <= year < high:
                    label = f"{low}-{high - 1}"
        if label is None:
            report.skipped.append(doc.id)
        else:
            report.slices[label].append(doc.text)
    return report


class Diachrony:
    """Semantic and frequency change of words across ordered time slices."""

    def __init__(self, vector_size: int = 50, window: int = 5, min_count: int = 5,
                 epochs: int = 30, seed: int = 0, min_token_length: int = 2,
                 stop_words: Optional[Sequence[str]] = None, trim: float = 0.15,
                 trim_rounds: int = 0):
        self.trim = trim
        self.trim_rounds = trim_rounds
        self.vector_size = vector_size
        self.window = window
        self.min_count = min_count
        self.epochs = epochs
        self.seed = seed
        self._mining = TextMining(min_token_length, stop_words)
        self.labels: List[str] = []
        self.models: Dict[str, Any] = {}
        self.counts: Dict[str, Counter] = {}
        self.skipped: List[str] = []

    def fit(self, slices: Union[Dict[str, Sequence[str]], Corpus], train: bool = True,
            edges: Optional[Sequence[int]] = None) -> "Diachrony":
        """Train one word2vec model and one word count per slice (dict order = time order).

        ``slices`` may be a ``Corpus`` with ``edges`` (year edges, see ``split_by_period``);
        it is cut by the year of the ``date`` metadata first. Documents without a date or
        outside the edges are left out and listed in ``self.skipped``.

        ``train=False`` only counts (for frequency work on lemmatised texts, which is fast).
        """
        if isinstance(slices, Corpus):
            if not edges:
                raise ValueError("A Corpus needs edges, e.g. edges=[1800, 1900, 2000]")
            report = split_by_period(slices, edges)
            self.skipped = report.skipped
            slices = report.slices
        self.labels = list(slices)
        for label, texts in slices.items():
            if train:
                self.models[label] = self._mining.train_word2vec(
                    texts, vector_size=self.vector_size, window=self.window,
                    min_count=self.min_count, epochs=self.epochs, seed=self.seed)
            counter: Counter = Counter()
            for text in texts:
                counter.update(self._mining._tokens([text])[0])  # pylint: disable=protected-access
            self.counts[label] = counter
        return self

    def _aligned(self, a: str, b: str, anchors: int) -> Tuple[List[str], np.ndarray, np.ndarray]:
        """Shared vocabulary, vectors of ``a`` and vectors of ``b`` rotated onto ``a``."""
        linalg = require("scipy.linalg", "scipy")
        wv_a, wv_b = self.models[a].wv, self.models[b].wv
        shared = [w for w in wv_a.index_to_key if w in wv_b.key_to_index]
        if len(shared) < 2:
            raise ValueError(f"Slices {a} and {b} share fewer than 2 words above min_count")
        mat_a = np.array([wv_a[w] for w in shared])
        mat_b = np.array([wv_b[w] for w in shared])
        # Anchors: the most frequent shared words (index_to_key is sorted by frequency).
        top = min(anchors, len(shared))
        keep = np.arange(top)
        rotation = np.eye(mat_a.shape[1])
        # Trimmed fit: words that moved most would bend the rotation towards themselves,
        # so after each fit the worst ``trim`` share of anchors is dropped and it is refitted.
        # Off by default (``trim_rounds=0``): on the synthetic test it dropped whole topic
        # clusters from the anchors, left them misaligned and raised their distance from
        # about 0.02 to 0.69, close to the word that really changed (0.76).
        for round_no in range(self.trim_rounds + 1):
            rotation, _scale = linalg.orthogonal_procrustes(mat_b[keep], mat_a[keep])
            if round_no == self.trim_rounds or len(keep) < 10:
                break
            error = np.linalg.norm(mat_b[keep] @ rotation - mat_a[keep], axis=1)
            keep = keep[np.argsort(error)[:max(int(len(keep) * (1 - self.trim)), 5)]]
        return shared, mat_a, mat_b @ rotation

    def semantic_change(self, a: str, b: str, top_n: int = 20,
                        anchors: int = 1000) -> List[WordChange]:
        """Words ranked by cosine distance between slice ``a`` and (aligned) slice ``b``."""
        shared, mat_a, mat_b = self._aligned(a, b, anchors)
        norm = np.linalg.norm(mat_a, axis=1) * np.linalg.norm(mat_b, axis=1)
        cosine = np.einsum("ij,ij->i", mat_a, mat_b) / np.where(norm == 0, 1.0, norm)
        order = np.argsort(1.0 - cosine)[::-1][:top_n]
        return [WordChange(shared[i], float(1.0 - cosine[i]),
                           self.counts[a][shared[i]], self.counts[b][shared[i]])
                for i in order]

    def consecutive_change(self, top_n: int = 20,
                           anchors: int = 1000) -> Dict[str, List[WordChange]]:
        """``semantic_change`` for every pair of neighbouring slices, keyed ``"a -> b"``."""
        return {f"{a} -> {b}": self.semantic_change(a, b, top_n, anchors)
                for a, b in zip(self.labels, self.labels[1:])}

    def frequency_change(self, a: str, b: str, top_n: int = 20,
                         min_total: int = 5) -> List[FrequencyChange]:
        """Words ranked by the G2 statistic of their count in ``a`` against ``b``."""
        stats = require("scipy.stats", "scipy")
        n_a, n_b = sum(self.counts[a].values()), sum(self.counts[b].values())
        if n_a == 0 or n_b == 0:
            raise ValueError("An empty slice has no frequencies")
        result = []
        for word in set(self.counts[a]) | set(self.counts[b]):
            c_a, c_b = self.counts[a][word], self.counts[b][word]
            if c_a + c_b < min_total:
                continue
            total = c_a + c_b
            g2 = 0.0
            for observed, size in ((c_a, n_a), (c_b, n_b)):
                expected = total * size / (n_a + n_b)
                if observed > 0:
                    g2 += 2.0 * observed * np.log(observed / expected)
            rel_a, rel_b = c_a / n_a * 1e6, c_b / n_b * 1e6
            # Add-0.5 smoothing, so a word absent from one slice gets a finite ratio.
            ratio = float(np.log2(((c_b + 0.5) / n_b) / ((c_a + 0.5) / n_a)))
            # The G2 term of the "word absent" cells is added for a full 2x2 test.
            for observed, size in ((n_a - c_a, n_a), (n_b - c_b, n_b)):
                expected = (n_a + n_b - total) * size / (n_a + n_b)
                if observed > 0 and expected > 0:
                    g2 += 2.0 * observed * np.log(observed / expected)
            result.append(FrequencyChange(word, c_a, c_b, rel_a, rel_b, ratio, float(g2),
                                          float(stats.chi2.sf(g2, 1))))
        result.sort(key=lambda r: r.g2, reverse=True)
        return result[:top_n]
