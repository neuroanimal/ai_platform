import numpy as np
from ai_platform.backend.service_layer.ai_algorithms.automl import AutoML, available_backends

print("backends:", available_backends())
X = np.random.default_rng(0).normal(size=(200, 4)); y = (X[:, 0] > 0).astype(int)
res = AutoML(backend="sklearn").fit(X, y, time_budget_s=10)
print(res.best_model, [(e.model, round(e.score, 2)) for e in res.leaderboard[:3]])
