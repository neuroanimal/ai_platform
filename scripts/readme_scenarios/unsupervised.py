import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import UnsupervisedLearning

X = np.vstack([np.random.default_rng(1).normal(c, 0.3, (50, 5)) for c in (0, 3, 6)])
ul = UnsupervisedLearning()
print("clusters:", np.bincount(ul.kmeans(X, n_clusters=3).labels))
pca = ul.pca(X, n_components=2)
print("PCA shape:", pca.transformed_data.shape, "explained:", pca.explained_variance.round(2))
