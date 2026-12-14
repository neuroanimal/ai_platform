"""
BentoML service: an ai_algorithms SVM classifier behind ``POST /predict``.

Run locally (127.0.0.1 only)::

    ~/repo/.venv.ai-free/bin/python -m bentoml serve \
        ai_platform.backend.ui_layer.bento.classifier_service:ClassifierService --port 3300

The model is trained at start-up on a small synthetic table (two informative columns), so
the service needs no files. ``POST /predict`` takes ``{"rows": [[x0, x1, ...], ...]}`` and
returns ``{"labels": [...]}``.
"""
# pylint: disable=import-outside-toplevel,too-few-public-methods,import-error,invalid-name
from typing import Dict, List

import bentoml

N_FEATURES = 4


@bentoml.service(name="aip_classifier")
class ClassifierService:
    """Holds one trained SVM from ``SupervisedLearning`` and predicts labels."""

    def __init__(self) -> None:
        """Train the model once, when the service worker starts."""
        import numpy as np
        from ai_platform.backend.service_layer.ai_algorithms import SupervisedLearning
        rng = np.random.default_rng(0)
        X = rng.standard_normal((200, N_FEATURES))
        y = (X[:, 0] + X[:, 1] > 0).astype(int)
        self.model = SupervisedLearning().svm(X, y).model

    @bentoml.api
    def predict(self, rows: List[List[float]]) -> Dict[str, List[int]]:
        """Class labels (0 or 1) for ``rows``, each with ``N_FEATURES`` numbers."""
        import numpy as np
        return {"labels": [int(v) for v in self.model.predict(np.asarray(rows, dtype=float))]}
