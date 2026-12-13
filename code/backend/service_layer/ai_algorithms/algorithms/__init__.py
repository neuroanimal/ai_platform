"""
Classic algorithm design: greedy methods and dynamic programming
"""
from .greedy import greedy_forward_selection, knapsack_greedy
from .dynamic_programming import knapsack_dp, lcs, viterbi

__all__ = ['greedy_forward_selection', 'knapsack_greedy', 'knapsack_dp', 'lcs', 'viterbi']
