from ai_platform.backend.service_layer.ai_algorithms import DiffusionImageGenerator

# tiny random test pipeline (not a real model: the picture is noise); default is sd-turbo
gen = DiffusionImageGenerator(model="hf-internal-testing/tiny-stable-diffusion-torch")
img = gen.generate("a red apple", steps=2, seed=0)[0]
print(type(img).__name__, img.size)
