from ai_platform.backend.service_layer.ai_algorithms import FewShotClassifier

texts = ["great film, loved it", "wonderful acting", "terrible plot", "boring and awful"]
clf = FewShotClassifier(method="prototype").fit(texts, ["pos", "pos", "neg", "neg"])
print(clf.predict(["what a lovely movie", "an awful waste of time"]))
print(clf.classes_, clf.predict_proba(["what a lovely movie"]).round(2))   # one column per class
