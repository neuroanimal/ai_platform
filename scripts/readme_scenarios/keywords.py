from ai_platform.backend.service_layer.ai_algorithms import TextMining

text = "Bank centralny podniósł stopy procentowe, bo inflacja w kraju wciąż rośnie."
print([(k, round(s, 2)) for k, s in TextMining().keywords(text, method="yake", top_n=3)])
