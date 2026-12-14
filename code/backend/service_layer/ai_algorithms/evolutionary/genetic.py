"""
Genetic algorithm with the DEAP variation operators.

``GeneticAlgorithm`` evolves a population of real-valued vectors (``bounds``)
or bit strings (``n_bits``) towards the optimum of an objective function:
tournament selection, crossover, mutation and elitism, one generation after
another. The crossover and mutation operators are DEAP's (``deap.tools``); the
loop is ours, so no global ``deap.creator`` classes are created.

Crossover operators (``CROSSOVERS``):

- real-valued: ``blend`` (BLX-alpha), ``sbx`` (simulated binary, bounded),
  ``one_point``, ``two_point``, ``uniform``;
- bit strings: ``one_point``, ``two_point``, ``uniform``.

``crossover(a, b, method)`` applies one operator to two parents, for use on its own.
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,too-few-public-methods,invalid-name
# Estimators take hyper-parameters in the constructor; X, y, C follow scikit-learn.
import copy
import random
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence, Tuple

import numpy as np

from .._optional import require

REAL_CROSSOVERS = ("blend", "sbx", "one_point", "two_point", "uniform")
BINARY_CROSSOVERS = ("one_point", "two_point", "uniform")
CROSSOVERS = REAL_CROSSOVERS


@dataclass
class GAResult:
    """Best individual found, its fitness, and the best/mean fitness per generation."""
    best: List
    best_fitness: float
    history_best: List[float] = field(default_factory=list)
    history_mean: List[float] = field(default_factory=list)
    evaluations: int = 0


def crossover(parent_a: Sequence, parent_b: Sequence, method: str = "two_point",
              bounds: Optional[Sequence[Tuple[float, float]]] = None, alpha: float = 0.5,
              eta: float = 15.0, indpb: float = 0.5) -> Tuple[List, List]:
    """Two children of two parents (the parents are not modified)."""
    tools = require("deap.tools", "deap")
    a, b = list(parent_a), list(parent_b)
    if method == "blend":
        tools.cxBlend(a, b, alpha)
    elif method == "sbx":
        if bounds is None:
            raise ValueError("sbx crossover needs bounds")
        tools.cxSimulatedBinaryBounded(a, b, eta, [lo for lo, _ in bounds],
                                       [hi for _, hi in bounds])
    elif method == "one_point":
        tools.cxOnePoint(a, b)
    elif method == "two_point":
        tools.cxTwoPoint(a, b)
    elif method == "uniform":
        tools.cxUniform(a, b, indpb)
    else:
        raise ValueError(f"Unknown crossover: {method}; known: {', '.join(REAL_CROSSOVERS)}")
    return a, b


class GeneticAlgorithm:
    """Generational GA with elitism; ``minimize=True`` (default) or maximise."""

    def __init__(self, objective: Callable[[Sequence], float],
                 bounds: Optional[Sequence[Tuple[float, float]]] = None,
                 n_bits: Optional[int] = None, population_size: int = 60,
                 generations: int = 100, crossover_method: Optional[str] = None,
                 crossover_rate: float = 0.9, mutation_rate: float = 0.2,
                 mutation_sigma: float = 0.1, tournament_size: int = 3, elitism: int = 2,
                 minimize: bool = True, seed: Optional[int] = None):
        if (bounds is None) == (n_bits is None):
            raise ValueError("give exactly one of bounds (real-valued) or n_bits (bit string)")
        self.binary = n_bits is not None
        self.crossover_method = crossover_method or ("two_point" if self.binary else "sbx")
        allowed = BINARY_CROSSOVERS if self.binary else REAL_CROSSOVERS
        if self.crossover_method not in allowed:
            raise ValueError(f"crossover {self.crossover_method!r} not for this encoding; "
                             f"known: {', '.join(allowed)}")
        self.objective = objective
        self.bounds = [tuple(map(float, b)) for b in bounds] if bounds is not None else None
        self.n_bits = n_bits
        self.population_size = population_size
        self.generations = generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.mutation_sigma = mutation_sigma  # Gaussian step as a fraction of each range
        self.tournament_size = tournament_size
        self.elitism = elitism
        self.minimize = minimize
        self.seed = seed

    def _random_individual(self, rng: random.Random) -> List:
        if self.binary:
            return [rng.randint(0, 1) for _ in range(self.n_bits)]  # ty: ignore[invalid-argument-type]  declared Optional until fit()/construction sets it; narrowing is by runtime guard
        return [rng.uniform(lo, hi) for lo, hi in self.bounds]  # ty: ignore[not-iterable]  bounds is None only for binary individuals; this branch is the real-valued one

    def _mutate(self, ind: List, rng: random.Random) -> None:
        """Bit flips, or Gaussian steps clipped to the bounds; per-gene rate 1/len."""
        rate = 1.0 / len(ind)
        for i, gene in enumerate(ind):
            if rng.random() < rate:
                if self.binary:
                    ind[i] = 1 - gene
                else:
                    lo, hi = self.bounds[i]  # ty: ignore[not-subscriptable]  classes_ is None only before fit(); predict requires a fitted model
                    step = rng.gauss(0.0, self.mutation_sigma * (hi - lo))
                    ind[i] = min(hi, max(lo, gene + step))

    def _select(self, population: List, scores: np.ndarray, rng: random.Random) -> List:
        """Tournament selection: the best of ``tournament_size`` random individuals."""
        picks = [rng.randrange(len(population)) for _ in range(self.tournament_size)]
        best = min(picks, key=lambda i: scores[i])
        return copy.copy(population[best])

    def run(self) -> GAResult:
        """Evolve and return the best individual (in the objective's own sign)."""
        rng = random.Random(self.seed)
        random.seed(self.seed)  # DEAP's operators draw from the global random module
        sign = 1.0 if self.minimize else -1.0
        population = [self._random_individual(rng) for _ in range(self.population_size)]
        scores = np.array([sign * self.objective(ind) for ind in population])
        evaluations = len(population)
        result = GAResult(best=[], best_fitness=float("inf"))
        for _ in range(self.generations):
            order = np.argsort(scores)
            elite = [copy.copy(population[i]) for i in order[:self.elitism]]
            children = []
            while len(children) < self.population_size - len(elite):
                a, b = self._select(population, scores, rng), self._select(population, scores, rng)
                if rng.random() < self.crossover_rate:
                    a, b = crossover(a, b, self.crossover_method, self.bounds)  # ty: ignore[invalid-argument-type]  declared Optional until fit()/construction sets it; narrowing is by runtime guard
                for child in (a, b):
                    if rng.random() < self.mutation_rate:
                        self._mutate(child, rng)
                    if not self.binary:
                        child[:] = [min(hi, max(lo, g)) for g, (lo, hi) in zip(child, self.bounds)]  # ty: ignore[invalid-argument-type]  declared Optional until fit()/construction sets it; narrowing is by runtime guard
                    children.append(child)
            population = elite + children[:self.population_size - len(elite)]
            scores = np.concatenate([scores[order[:self.elitism]],
                                     [sign * self.objective(c) for c in population[len(elite):]]])
            evaluations += len(population) - len(elite)
            result.history_best.append(float(sign * scores.min()))
            result.history_mean.append(float(sign * scores.mean()))
        best = int(np.argmin(scores))
        result.best, result.best_fitness = population[best], float(sign * scores[best])
        result.evaluations = evaluations
        return result
