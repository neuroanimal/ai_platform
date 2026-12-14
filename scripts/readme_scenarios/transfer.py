import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import TransferLearningClassifier

rng = np.random.default_rng(0)
imgs = [np.full((64, 64, 3), c, np.uint8) + rng.integers(0, 20, (64, 64, 3), dtype=np.uint8)
        for c in [20] * 6 + [200] * 6]                        # dark vs bright
y = [0] * 6 + [1] * 6
clf = TransferLearningClassifier().fit(imgs, y)               # timm resnet18 features + logistic head
print(clf.predict(imgs[:2] + imgs[-2:]))
