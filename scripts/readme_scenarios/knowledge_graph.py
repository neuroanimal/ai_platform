from ai_platform.backend.service_layer.ai_algorithms import KnowledgeGraph

kg = KnowledgeGraph()
kg.add_triples([("Warsaw", "capitalOf", "Poland"), ("Poland", "memberOf", "EU")])
print(kg.shortest_path("Warsaw", "EU"))
print(kg.neighbours("Poland"))
