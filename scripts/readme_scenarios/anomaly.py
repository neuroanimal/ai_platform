import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import AnomalyDetection

x = np.random.default_rng(0).normal(size=(300, 2)); x[:3] += 8   # three planted outliers
res = AnomalyDetection().isolation_forest(x, contamination=0.01)
print("scores:", res.anomaly_scores.shape, "flagged:", int(np.sum(res.anomalies)))
