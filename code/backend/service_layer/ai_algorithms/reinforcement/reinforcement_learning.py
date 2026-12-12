"""
Reinforcement learning: own tabular Q-learning and deep RL with Stable-Baselines3.

Environments are Gymnasium environments (``gymnasium.make("FrozenLake-v1")``)
or their ids.

- ``QLearningAgent`` (own implementation): tabular Q-learning (Watkins 1989)
  with epsilon-greedy exploration decaying per episode, for discrete state and
  action spaces (FrozenLake-v1, Taxi-v4, CliffWalking). Update:
  Q(s,a) += alpha * (r + gamma * max_a' Q(s',a') - Q(s,a)), no bootstrap at the end.
- ``DeepRLAgent``: PPO, A2C, DQN, SAC, TD3 or DDPG from Stable-Baselines3
  (``algorithm=``), for continuous observations such as CartPole.

``evaluate`` returns the mean and std of the episode return with greedy actions.
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,too-few-public-methods,invalid-name
# Estimators take hyper-parameters in the constructor; X, y, C follow scikit-learn.
from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple

import numpy as np

from .._optional import require

SB3_ALGORITHMS = ("PPO", "A2C", "DQN", "SAC", "TD3", "DDPG")


def make_env(env: Any, **kwargs):
    """A Gymnasium environment from an id or an existing environment."""
    if isinstance(env, str):
        gymnasium = require("gymnasium")
        return gymnasium.make(env, **kwargs)
    return env


@dataclass
class TrainingResult:
    """Return of every training episode."""
    episode_returns: List[float] = field(default_factory=list)


class QLearningAgent:
    """Tabular Q-learning for discrete Gymnasium environments."""

    def __init__(self, env: Any, alpha: float = 0.1, gamma: float = 0.99,
                 epsilon: float = 1.0, epsilon_min: float = 0.05, epsilon_decay: float = 0.999,
                 seed: Optional[int] = 0, **env_kwargs):
        self.env = make_env(env, **env_kwargs)
        n_states = getattr(self.env.observation_space, "n", None)
        n_actions = getattr(self.env.action_space, "n", None)
        if n_states is None or n_actions is None:
            raise ValueError("tabular Q-learning needs discrete observation and action spaces")
        self.q = np.zeros((n_states, n_actions))
        self.alpha, self.gamma = alpha, gamma
        self.epsilon, self.epsilon_min, self.epsilon_decay = epsilon, epsilon_min, epsilon_decay
        self.seed = seed
        self.rng = np.random.default_rng(seed)

    def act(self, state: int, greedy: bool = False) -> int:
        """Epsilon-greedy action (ties broken at random)."""
        if not greedy and self.rng.random() < self.epsilon:
            return int(self.rng.integers(self.q.shape[1]))
        best = np.flatnonzero(self.q[state] == self.q[state].max())
        return int(self.rng.choice(best))

    def train(self, episodes: int = 5000, max_steps: int = 200) -> TrainingResult:
        """Run training episodes and update the Q-table."""
        result = TrainingResult()
        for episode in range(episodes):
            state, _ = self.env.reset(seed=None if self.seed is None else self.seed + episode)
            total = 0.0
            for _ in range(max_steps):
                action = self.act(state)
                nxt, reward, terminated, truncated, _ = self.env.step(action)
                target = reward + (0.0 if terminated else self.gamma * self.q[nxt].max())
                self.q[state, action] += self.alpha * (target - self.q[state, action])
                state, total = nxt, total + reward
                if terminated or truncated:
                    break
            self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)
            result.episode_returns.append(total)
        return result

    def policy(self) -> np.ndarray:
        """Greedy action of every state."""
        return np.argmax(self.q, axis=1)

    def evaluate(self, episodes: int = 100, max_steps: int = 200) -> Tuple[float, float]:
        """Mean and std of the return with greedy actions."""
        returns = []
        for episode in range(episodes):
            state, _ = self.env.reset(seed=10_000 + episode)
            total = 0.0
            for _ in range(max_steps):
                state, reward, terminated, truncated, _ = self.env.step(self.act(state, True))
                total += reward
                if terminated or truncated:
                    break
            returns.append(total)
        return float(np.mean(returns)), float(np.std(returns))


class DeepRLAgent:
    """Stable-Baselines3 agent with train / predict / evaluate."""

    def __init__(self, env: Any, algorithm: str = "PPO", policy: str = "MlpPolicy",
                 seed: Optional[int] = 0, verbose: int = 0, **algo_kwargs):
        algorithm = algorithm.upper()
        if algorithm not in SB3_ALGORITHMS:
            raise ValueError(f"Unknown algorithm: {algorithm}; known: {', '.join(SB3_ALGORITHMS)}")
        sb3 = require("stable_baselines3", "stable-baselines3")
        self.env = make_env(env)
        self.algorithm = algorithm
        self.model = getattr(sb3, algorithm)(policy, self.env, seed=seed, verbose=verbose,
                                             **algo_kwargs)

    def train(self, total_timesteps: int = 20_000) -> "DeepRLAgent":
        """Learn for ``total_timesteps`` environment steps."""
        self.model.learn(total_timesteps=total_timesteps)
        return self

    def predict(self, observation, deterministic: bool = True):
        """Action for one observation."""
        action, _ = self.model.predict(observation, deterministic=deterministic)
        return action

    def evaluate(self, episodes: int = 10) -> Tuple[float, float]:
        """Mean and std of the return with deterministic actions."""
        evaluation = require("stable_baselines3.common.evaluation", "stable-baselines3")
        mean, std = evaluation.evaluate_policy(self.model, self.env, n_eval_episodes=episodes,
                                               deterministic=True)
        return float(mean), float(std)

    def save(self, path: str) -> None:
        """Save the trained model (zip)."""
        self.model.save(path)
