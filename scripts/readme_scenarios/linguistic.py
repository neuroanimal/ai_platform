from ai_platform.backend.service_layer.ai_algorithms import LinguisticAnalyzer

a = LinguisticAnalyzer().spacy_analyze("Koty piją mleko.", language="pl")
print([(t["text"], t["lemma"], t["pos"]) for t in a.tokens])
