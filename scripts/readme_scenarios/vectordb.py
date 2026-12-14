from ai_platform.common.vectordb.faiss_adapter import FAISSAdapter

db = FAISSAdapter()                 # in-process; also chromadb, qdrant, pgvector, lancedb, ...
db.connect({"dimension": 3, "metric": "cosine"})
db.insert([[1, 0, 0], [0, 1, 0], [0.7, 0.7, 0]], [{"id": "x"}, {"id": "y"}, {"id": "xy"}])
print([(r["id"], round(r["score"], 3)) for r in db.search([0.9, 0.1, 0], top_k=2)])
