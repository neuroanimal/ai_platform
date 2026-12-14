import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import TimeSeriesForecasting

t = np.arange(120)
y = 10 + 0.1 * t + np.sin(t / 6) + np.random.default_rng(0).normal(0, 0.1, 120)
fc = TimeSeriesForecasting().arima(y, order=(2, 1, 1), steps=5)
print("next 5:", fc.predictions.round(2))
