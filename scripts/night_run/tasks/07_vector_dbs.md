G6: verify the vector database adapters for real.
- Adapters in `code/common/vectordb/`. Chroma, Qdrant (client), FAISS are installed.
  Install clients `weaviate-client`, `pymilvus`, `pgvector psycopg2-binary`
  (dry-run each). Start servers in Docker (`aip-qdrant`, `aip-weaviate`,
  `aip-milvus` standalone, `aip-pgvector` with the pgvector/pgvector image).
- One shared live test (parametrised over the adapters, skipping when a server is not
  up): connect, insert 20 vectors with metadata, search top-5, filter, delete.
  Fix adapters that do not match the real client APIs. Pinecone: skip (no key).
- Stop and remove the containers at the end.
