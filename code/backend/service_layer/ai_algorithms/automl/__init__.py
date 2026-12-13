"""AutoML: one interface over FLAML, H2O, mljar-supervised and a scikit-learn baseline."""
from .automl import AutoML, AutoMLResult, LeaderboardEntry, available_backends

__all__ = ["AutoML", "AutoMLResult", "LeaderboardEntry", "available_backends"]
