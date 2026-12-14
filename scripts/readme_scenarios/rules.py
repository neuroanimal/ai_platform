from ai_platform.backend.service_layer.ai_algorithms.knowledge import KnowledgeBase

kb = KnowledgeBase()
kb.tell("anna", "parentOf", "bob"); kb.tell("bob", "parentOf", "carl")
kb.add_rule([("?x", "parentOf", "?y"), ("?y", "parentOf", "?z")], ("?x", "grandparentOf", "?z"))
kb.infer()
print(kb.ask(("?who", "grandparentOf", "carl")))
