from ai_platform.backend.service_layer.ai_algorithms import LoRATextClassifier

texts = ["wspaniały film", "świetna gra aktorska", "okropny scenariusz", "nudne i złe"] * 3
labels = ["pos", "pos", "neg", "neg"] * 3
clf = LoRATextClassifier(epochs=15, lr=1e-3).fit(texts, labels)  # only adapters + head train
print(clf.predict(["wspaniała zabawa", "okropna nuda"]))
