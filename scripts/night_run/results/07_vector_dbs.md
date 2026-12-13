# 07_vector_dbs - result

Status: **done** (Pinecone skipped by design, Lantern not run live)
Start 00:57, end about 01:12 (2026-12-13). Commit: see `git log` (feat(vectordb) 0b0ca0b).

## What was done
- Installed (dry-run first) into `.venv.ai313`: weaviate-client 4.25.1, pymilvus 3.0.4,
  pgvector 0.5.1, psycopg2-binary 2.9.13 (+ validators). No constraint conflicts. The check
  `find <Back-End venv> -newer marker` printed nothing. (The Weaviate adapter uses REST and
  the pgvector adapter psycopg 3, so those clients are installed but not used by the adapters.)
- Containers (all stopped and removed, `/tmp/aip_milvus` deleted):
  - `docker run -d --name aip-qdrant -p 6333:6333 qdrant/qdrant`
  - `docker run -d --name aip-weaviate -p 8080:8080 -e AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED=true -e PERSISTENCE_DATA_PATH=/var/lib/weaviate -e DEFAULT_VECTORIZER_MODULE=none -e CLUSTER_HOSTNAME=node1 semitechnologies/weaviate`
  - `docker run -d --name aip-milvus -p 19530:19530 -p 9091:9091 -v /tmp/aip_milvus/embedEtcd.yaml:/milvus/configs/embedEtcd.yaml -e DEPLOY_MODE=STANDALONE -e ETCD_USE_EMBED=true -e ETCD_DATA_DIR=/var/lib/milvus/etcd -e ETCD_CONFIG_PATH=/milvus/configs/embedEtcd.yaml -e COMMON_STORAGETYPE=local milvusdb/milvus:latest milvus run standalone`
    (without `DEPLOY_MODE` the 3.x image panics "embedded etcd can not be used under distributed mode")
  - `docker run -d --name aip-pgvector -p 5432:5432 -e POSTGRES_PASSWORD=aip pgvector/pgvector:pg16`
  - `docker run -d --name aip-chroma -p 8000:8000 chromadb/chroma:latest`
- Finding: the adapters had **no filter and no delete** at all, so both were added
  (`search(..., where=None)` equality filter, `delete(ids)`), in Chroma, FAISS (filter in Python,
  delete rebuilds the flat index), Qdrant, Weaviate (metadata keys declared as exact-match
  properties `meta_<key>`, GraphQL where, DELETE by uuid), Milvus (filter expression, delete by pk),
  PGVector (JSONB `@>`, `DELETE ... ANY`). `VectorDBAdapter.delete` is non-abstract.
- Real-API bug fixed: Milvus search needed `consistency_level="Strong"`, otherwise a delete was
  not visible to the next search.
- New `test/functional/integration_test/test_vectordb_live.py`: 7 cases (chroma-memory, chroma-server,
  faiss, qdrant, weaviate, milvus, pgvector), 20 vectors, top-5, filter (one and two keys), delete
  incl. unknown id; skips when the server is down. Result with all servers up: **7 passed**.
- Unit tests (local, remote, architecture rule): 54 passed; the Weaviate and Milvus fakes in
  `test_vectordb_remote.py` were adjusted to the new calls. Pylint 9.94/10 on changed files
  (only pre-existing `unnecessary-pass` in base.py; import errors disabled, pylint cannot resolve the `ai_platform` alias).

## Skipped / not verified
- Pinecone (no key). Lantern, Elasticsearch, OpenSearch, LanceDB, SQLite, txtai: no `where`/`delete`, not run.
- Qdrant client 1.16.2 warns about server 1.20.3 (version skew, works).
- Images pulled and left in Docker: qdrant/qdrant, semitechnologies/weaviate, milvusdb/milvus, pgvector/pgvector:pg16, chromadb/chroma.

## Follow-ups
Recorded in `TODO.md` item 0c.
