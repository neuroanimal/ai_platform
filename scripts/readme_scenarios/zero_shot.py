from ai_platform.backend.service_layer.ai_algorithms import ZeroShotClassifier

zs = ZeroShotClassifier(method="embedding")      # also "nli" and "llm"
for r in zs.classify(["Bank centralny podniósł stopy procentowe.", "Drużyna wygrała mecz 3:1."],
                     labels=["ekonomia", "sport", "polityka"]):
    print(r.label, round(max(r.scores), 2))
