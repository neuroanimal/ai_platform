"""
Unsupervised Learning Algorithms - Minimal API wrappers
"""
import numpy as np
from typing import Optional
from dataclasses import dataclass

from .._optional import installed, require

try:
    from sklearn.cluster import KMeans, DBSCAN, AgglomerativeClustering
    from sklearn.decomposition import PCA, FastICA, TruncatedSVD
    from sklearn.decomposition import DictionaryLearning, MiniBatchDictionaryLearning
    from sklearn.manifold import LocallyLinearEmbedding
    from sklearn.preprocessing import StandardScaler
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

# Separate from scikit-learn: only autoencoder() needs TensorFlow, so a missing
# TensorFlow must not disable the scikit-learn methods (it used to, when both
# were imported in one try block). TensorFlow is imported only when
# autoencoder() runs: a module-level import made every import of ai_algorithms
# slow and made a later ``import paddle`` (PaddleOCR) segfault.
TF_AVAILABLE = installed("tensorflow")

@dataclass
class ClusterResult:
    labels: np.ndarray
    centers: Optional[np.ndarray] = None
    n_clusters: Optional[int] = None

@dataclass
class DimensionReductionResult:
    transformed_data: np.ndarray
    components: Optional[np.ndarray] = None
    explained_variance: Optional[np.ndarray] = None
    singular_values: Optional[np.ndarray] = None
    reconstruction_error: Optional[float] = None

class UnsupervisedLearning:
    """Minimal wrappers for unsupervised learning algorithms"""

    def __init__(self):
        self.scaler = StandardScaler() if SKLEARN_AVAILABLE else None

    def kmeans(self, data: np.ndarray, n_clusters: int = 3, **kwargs) -> ClusterResult:
        """K-means clustering"""
        if not SKLEARN_AVAILABLE:
            raise ImportError("scikit-learn required (pip install scikit-learn)")

        model = KMeans(n_clusters=n_clusters, **kwargs)
        labels = model.fit_predict(data)

        return ClusterResult(
            labels=labels,
            centers=model.cluster_centers_,
            n_clusters=n_clusters
        )

    def dbscan(self, data: np.ndarray, eps: float = 0.5, min_samples: int = 5, **kwargs) -> ClusterResult:
        """DBSCAN clustering"""
        if not SKLEARN_AVAILABLE:
            raise ImportError("scikit-learn required (pip install scikit-learn)")

        model = DBSCAN(eps=eps, min_samples=min_samples, **kwargs)
        labels = model.fit_predict(data)

        return ClusterResult(
            labels=labels,
            n_clusters=len(set(labels)) - (1 if -1 in labels else 0)
        )

    def hierarchical(self, data: np.ndarray, n_clusters: int = 3, linkage: str = 'ward', **kwargs) -> ClusterResult:
        """Hierarchical clustering"""
        if not SKLEARN_AVAILABLE:
            raise ImportError("scikit-learn required (pip install scikit-learn)")

        model = AgglomerativeClustering(n_clusters=n_clusters, linkage=linkage, **kwargs)
        labels = model.fit_predict(data)

        return ClusterResult(
            labels=labels,
            n_clusters=n_clusters
        )

    def pca(self, data: np.ndarray, n_components: Optional[int] = None, **kwargs) -> DimensionReductionResult:
        """Principal Component Analysis"""
        if not SKLEARN_AVAILABLE:
            raise ImportError("scikit-learn required (pip install scikit-learn)")

        model = PCA(n_components=n_components, **kwargs)
        transformed = model.fit_transform(data)

        return DimensionReductionResult(
            transformed_data=transformed,
            components=model.components_,
            explained_variance=model.explained_variance_ratio_
        )

    def ica(self, data: np.ndarray, n_components: Optional[int] = None, **kwargs) -> DimensionReductionResult:
        """Independent Component Analysis"""
        if not SKLEARN_AVAILABLE:
            raise ImportError("scikit-learn required (pip install scikit-learn)")

        model = FastICA(n_components=n_components, **kwargs)
        transformed = model.fit_transform(data)

        return DimensionReductionResult(
            transformed_data=transformed,
            components=model.components_
        )

    def svd(self, data: np.ndarray, n_components: Optional[int] = None, truncated: bool = True,
            **kwargs) -> DimensionReductionResult:
        """Singular Value Decomposition X = U S V^T.

        ``truncated=True`` uses scikit-learn's TruncatedSVD (no centring, works on
        sparse matrices, e.g. TF-IDF - this is LSA); ``n_components`` defaults to
        ``min(n_samples, n_features) - 1``. ``truncated=False`` is the exact
        ``numpy.linalg.svd``; the projection U*S is cut to ``n_components``.
        """
        if not truncated:
            u, s, vt = np.linalg.svd(np.asarray(data, dtype=float), full_matrices=False)
            k = len(s) if n_components is None else n_components
            return DimensionReductionResult(
                transformed_data=u[:, :k] * s[:k],
                components=vt[:k],
                explained_variance=(s[:k] ** 2) / np.sum(s ** 2),
                singular_values=s[:k]
            )
        if not SKLEARN_AVAILABLE:
            raise ImportError("scikit-learn required (pip install scikit-learn)")

        k = n_components if n_components is not None else max(1, min(data.shape) - 1)
        model = TruncatedSVD(n_components=k, **kwargs)
        transformed = model.fit_transform(data)

        return DimensionReductionResult(
            transformed_data=transformed,
            components=model.components_,
            explained_variance=model.explained_variance_ratio_,
            singular_values=model.singular_values_
        )

    def dictionary_learning(self, data: np.ndarray, n_components: int = 8, alpha: float = 1.0,
                            mini_batch: bool = False, **kwargs) -> DimensionReductionResult:
        """Sparse dictionary learning: X ~ codes @ dictionary, codes L1-sparse.

        ``transformed_data`` holds the sparse codes, ``components`` the learned
        dictionary atoms; ``alpha`` controls sparsity. ``mini_batch=True`` uses
        MiniBatchDictionaryLearning for larger datasets.
        """
        if not SKLEARN_AVAILABLE:
            raise ImportError("scikit-learn required (pip install scikit-learn)")

        cls = MiniBatchDictionaryLearning if mini_batch else DictionaryLearning
        model = cls(n_components=n_components, alpha=alpha, **kwargs)
        codes = model.fit_transform(data)
        error = float(np.linalg.norm(data - codes @ model.components_) / np.linalg.norm(data))

        return DimensionReductionResult(
            transformed_data=codes,
            components=model.components_,
            reconstruction_error=error
        )

    def lle(self, data: np.ndarray, n_components: int = 2, n_neighbors: int = 10,
            method: str = 'standard', **kwargs) -> DimensionReductionResult:
        """Locally Linear Embedding (non-linear manifold learning).

        ``method`` is one of scikit-learn's ``standard``, ``modified``, ``hessian``
        or ``ltsa``; ``hessian`` needs ``n_neighbors > n_components * (n_components + 3) / 2``.
        """
        if not SKLEARN_AVAILABLE:
            raise ImportError("scikit-learn required (pip install scikit-learn)")

        model = LocallyLinearEmbedding(n_components=n_components, n_neighbors=n_neighbors,
                                       method=method, **kwargs)
        transformed = model.fit_transform(data)

        return DimensionReductionResult(
            transformed_data=transformed,
            reconstruction_error=float(model.reconstruction_error_)
        )

    def tsne(self, data: np.ndarray, n_components: int = 2, perplexity: float = 30.0,
             random_state: Optional[int] = 0, **kwargs) -> DimensionReductionResult:
        """t-SNE (scikit-learn): non-linear embedding for visualisation.

        Preserves local neighbourhoods, not global distances; there is no
        ``transform`` for new points. ``perplexity`` must be below ``n_samples``.
        """
        if not SKLEARN_AVAILABLE:
            raise ImportError("scikit-learn required (pip install scikit-learn)")
        from sklearn.manifold import TSNE  # pylint: disable=import-outside-toplevel

        model = TSNE(n_components=n_components, perplexity=min(perplexity, len(data) - 1),
                     random_state=random_state, **kwargs)
        transformed = model.fit_transform(data)

        return DimensionReductionResult(
            transformed_data=transformed,
            reconstruction_error=float(model.kl_divergence_)
        )

    def umap(self, data: np.ndarray, n_components: int = 2, n_neighbors: int = 15,
             min_dist: float = 0.1, random_state: Optional[int] = 0,
             **kwargs) -> DimensionReductionResult:
        """UMAP (umap-learn): non-linear manifold embedding, faster than t-SNE.

        Keeps more of the global structure than t-SNE and, unlike it, can embed
        new points: use the reducer from ``umap_reducer`` and its ``transform``.
        """
        reducer = self.umap_reducer(n_components, n_neighbors, min_dist, random_state, **kwargs)
        transformed = reducer.fit_transform(data)

        return DimensionReductionResult(transformed_data=transformed)

    @staticmethod
    def umap_reducer(n_components: int = 2, n_neighbors: int = 15, min_dist: float = 0.1,
                     random_state: Optional[int] = 0, **kwargs):
        """An unfitted ``umap.UMAP`` reducer (use its fit / transform for new data)."""
        umap = require("umap", "umap-learn")
        return umap.UMAP(n_components=n_components, n_neighbors=n_neighbors,
                         min_dist=min_dist, random_state=random_state, **kwargs)

    def autoencoder(self, data: np.ndarray, encoding_dim: int = 32, epochs: int = 50) -> DimensionReductionResult:
        """Simple autoencoder for dimensionality reduction"""
        if not TF_AVAILABLE:
            raise ImportError("tensorflow required (pip install tensorflow)")
        tf = require("tensorflow")

        input_dim = data.shape[1]

        # Build autoencoder
        encoder = tf.keras.Sequential([
            tf.keras.layers.Dense(encoding_dim, activation='relu', input_shape=(input_dim,)),
        ])

        decoder = tf.keras.Sequential([
            tf.keras.layers.Dense(input_dim, activation='sigmoid', input_shape=(encoding_dim,))
        ])

        autoencoder = tf.keras.Sequential([encoder, decoder])
        autoencoder.compile(optimizer='adam', loss='mse')

        # Train
        autoencoder.fit(data, data, epochs=epochs, verbose=0)

        # Get encoded representation
        encoded = encoder.predict(data, verbose=0)

        return DimensionReductionResult(
            transformed_data=encoded
        )
