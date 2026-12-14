"""Regression test: ``hog_features`` passes ``metadata`` to ``FeatureResult``."""
import numpy as np
import pytest

from ai_platform.backend.service_layer.ai_algorithms.computer_vision import computer_vision as cv


def test_hog_features_returns_metadata():
    """HOG features carry the extraction parameters in ``metadata``."""
    pytest.importorskip("skimage")
    image = np.random.RandomState(0).rand(32, 32)
    result = cv.ComputerVision().hog_features(image)
    assert result.metadata["orientations"] == 9
    assert result.features.size > 0
