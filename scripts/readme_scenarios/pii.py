from ai_platform.backend.service_layer.ai_algorithms.text.pii import PIIDetector

d = PIIDetector()
text = "Write to jan.kowalski@example.com or call +48 601 234 567."
print([(f.entity_type, text[f.start:f.end]) for f in d.detect(text, language="en")])
print(d.anonymize(text, language="en"))
