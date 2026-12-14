import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import ToyDDPM

data = np.random.default_rng(0).normal([2, -2], 0.3, size=(500, 2))
ddpm = ToyDDPM(n_steps=50, epochs=300, seed=0).fit(data)
s = ddpm.sample(200, seed=1)
print("samples", s.shape, "mean ~", s.mean(axis=0).round(1))
