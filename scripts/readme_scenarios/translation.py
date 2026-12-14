from ai_platform.backend.service_layer.ai_algorithms import Translator

print(Translator().translate(["Dzień dobry, jak się masz?"], source="pl", target="en"))
