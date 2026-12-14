import numpy as np
from ai_platform.backend.service_layer.ai_algorithms import CLIPEncoder

red = np.zeros((64, 64, 3), np.uint8); red[..., 0] = 255
blue = np.zeros((64, 64, 3), np.uint8); blue[..., 2] = 255
clip = CLIPEncoder()
print(clip.classify([red, blue], ["a red square", "a blue square"]))
print(clip.search("a blue square", [red, blue], top_k=1))
