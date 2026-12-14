import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import SupervisedLearning
from ai_platform.backend.service_layer.ai_algorithms.supervised import cross_validate_model, grid_search

rng = np.random.default_rng(0)
X = rng.normal(size=(200, 4)); y = (X[:, 0] + X[:, 1] > 0).astype(int)
fit = SupervisedLearning().svm(X, y)                         # SupervisedResult(model, train_score, ...)
print("train score:", round(fit.train_score, 2))
print("5-fold CV:", round(cross_validate_model(fit.model, X, y, n_splits=5, random_state=0).mean["score"], 2))
best = grid_search(SupervisedLearning().svm(X, y).model[-1], {"C": [0.1, 1, 10]}, X, y, random_state=0)
print("best params:", best.best_params, round(best.best_score, 2))
