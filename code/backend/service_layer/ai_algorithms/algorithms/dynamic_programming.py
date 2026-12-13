"""
Dynamic programming: 0/1 knapsack, longest common subsequence and Viterbi.

Each problem has overlapping subproblems and optimal substructure, so a table
of sub-results is filled once instead of recursing exponentially.
"""
# pylint: disable=invalid-name
from typing import Sequence

import numpy as np


def knapsack_dp(values: Sequence[float], weights: Sequence[int], capacity: int):
    """Exact 0/1 knapsack, O(n * capacity); returns ``(total_value, chosen_indices)``.

    ``weights`` and ``capacity`` must be integers.
    """
    n = len(values)
    if any(int(w) != w for w in weights) or int(capacity) != capacity:
        raise ValueError("weights and capacity must be integers")
    table = np.zeros((n + 1, int(capacity) + 1))
    for i in range(1, n + 1):
        w, v = int(weights[i - 1]), values[i - 1]
        table[i] = table[i - 1]
        if w <= capacity:
            table[i, w:] = np.maximum(table[i - 1, w:], table[i - 1, :capacity + 1 - w] + v)
    chosen, c = [], int(capacity)
    for i in range(n, 0, -1):
        if table[i, c] != table[i - 1, c]:
            chosen.append(i - 1)
            c -= int(weights[i - 1])
    return float(table[n, int(capacity)]), sorted(chosen)


def lcs(a: Sequence, b: Sequence):
    """Longest common subsequence of two sequences; returns the subsequence (same type of items).

    For strings the result is a string, otherwise a list.
    """
    n, m = len(a), len(b)
    table = np.zeros((n + 1, m + 1), dtype=int)
    for i in range(n):
        for j in range(m):
            table[i + 1, j + 1] = (table[i, j] + 1 if a[i] == b[j]
                                   else max(table[i, j + 1], table[i + 1, j]))
    out, i, j = [], n, m
    while i and j:
        if a[i - 1] == b[j - 1]:
            out.append(a[i - 1])
            i, j = i - 1, j - 1
        elif table[i - 1, j] >= table[i, j - 1]:
            i -= 1
        else:
            j -= 1
    out.reverse()
    return "".join(out) if isinstance(a, str) and isinstance(b, str) else out


def viterbi(observations: Sequence[int], start_prob, trans_prob, emit_prob):
    """Most probable hidden-state path of an HMM; returns ``(path, log_probability)``.

    ``start_prob`` (S,), ``trans_prob`` (S, S) and ``emit_prob`` (S, O) are
    probabilities; the computation is in log space, so long sequences do not
    underflow.
    """
    with np.errstate(divide="ignore"):
        log_start, log_trans, log_emit = (np.log(np.asarray(p, dtype=float))
                                          for p in (start_prob, trans_prob, emit_prob))
    T, S = len(observations), len(log_start)
    delta = np.full((T, S), -np.inf)
    back = np.zeros((T, S), dtype=int)
    delta[0] = log_start + log_emit[:, observations[0]]
    for t in range(1, T):
        scores = delta[t - 1][:, None] + log_trans
        back[t] = np.argmax(scores, axis=0)
        delta[t] = scores[back[t], np.arange(S)] + log_emit[:, observations[t]]
    path = [int(np.argmax(delta[-1]))]
    for t in range(T - 1, 0, -1):
        path.append(int(back[t, path[-1]]))
    path.reverse()
    return path, float(delta[-1].max())
