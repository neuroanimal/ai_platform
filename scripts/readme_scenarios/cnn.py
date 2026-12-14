import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import CNNClassifier

rng = np.random.default_rng(0)
X = rng.normal(size=(120, 1, 12, 12)).astype("float32")
y = (np.arange(120) % 2); X[y == 1, :, :6, :] += 2.0       # class 1: bright top half
clf = CNNClassifier(epochs=15, seed=0).fit(X, y)
print("accuracy:", round(clf.score(X, y), 2))
