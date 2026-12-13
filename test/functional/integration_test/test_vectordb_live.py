"""Live integration test of the vector database adapters (one shared scenario).

Scenario per adapter: connect, insert 20 vectors with metadata, search top-5,
search with a metadata filter, delete, search again. A test is skipped when its
server is not reachable, so the suite is safe on machines without Docker.
Pinecone is not covered (needs an account and key).

Endpoints can be overridden with environment variables:

    AI_PLATFORM_QDRANT_URL      default http://127.0.0.1:6333
    AI_PLATFORM_WEAVIATE_URL    default http://127.0.0.1:8080
    AI_PLATFORM_MILVUS_URI      default http://127.0.0.1:19530
    AI_PLATFORM_PGVECTOR_DSN    default postgresql://postgres:aip@127.0.0.1:5432/postgres
    AI_PLATFORM_CHROMA_HOST     default 127.0.0.1 (port 8000), tested besides the
                                always-available in-memory Chroma

Servers used when the test was written (container names ``aip-*``)::

    # Qdrant: client and server must be within one minor version. qdrant-client 1.16.x
    # (pinned <1.17 in pyproject.toml) goes with server v1.16.2; `latest` (v1.20.3)
    # makes the client warn about an incompatible version.
    docker run -d --name aip-qdrant -p 6333:6333 qdrant/qdrant:v1.16.2
    docker run -d --name aip-weaviate -p 8080:8080 \\
        -e AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED=true \\
        -e PERSISTENCE_DATA_PATH=/var/lib/weaviate -e DEFAULT_VECTORIZER_MODULE=none \\
        -e CLUSTER_HOSTNAME=node1 semitechnologies/weaviate
    docker run -d --name aip-chroma -p 8000:8000 chromadb/chroma
    # Milvus standalone with embedded etcd. The 3.x image (pymilvus 3.0.x) refuses to
    # start without DEPLOY_MODE=STANDALONE (the default is a cluster deployment that
    # expects separate etcd/MinIO/Pulsar services); 2.x images did not need it:
    docker run -d --name aip-milvus -p 19530:19530 -p 9091:9091 \\
        -v <dir>/embedEtcd.yaml:/milvus/configs/embedEtcd.yaml -e DEPLOY_MODE=STANDALONE \\
        -e ETCD_USE_EMBED=true -e ETCD_DATA_DIR=/var/lib/milvus/etcd \\
        -e ETCD_CONFIG_PATH=/milvus/configs/embedEtcd.yaml -e COMMON_STORAGETYPE=local \\
        milvusdb/milvus milvus run standalone
    docker run -d --name aip-pgvector -p 5432:5432 -e POSTGRES_PASSWORD=aip pgvector/pgvector:pg16
"""

import os
import socket
import urllib.parse
import uuid

import pytest

from ai_platform.common.vectordb.chromadb_adapter import ChromaDBAdapter
from ai_platform.common.vectordb.faiss_adapter import FAISSAdapter
from ai_platform.common.vectordb.milvus_adapter import MilvusAdapter
from ai_platform.common.vectordb.pgvector_adapter import PGVectorAdapter
from ai_platform.common.vectordb.qdrant_adapter import QdrantAdapter
from ai_platform.common.vectordb.weaviate_adapter import WeaviateAdapter

QDRANT_URL = os.environ.get("AI_PLATFORM_QDRANT_URL", "http://127.0.0.1:6333")
WEAVIATE_URL = os.environ.get("AI_PLATFORM_WEAVIATE_URL", "http://127.0.0.1:8080")
MILVUS_URI = os.environ.get("AI_PLATFORM_MILVUS_URI", "http://127.0.0.1:19530")
PGVECTOR_DSN = os.environ.get("AI_PLATFORM_PGVECTOR_DSN",
                              "postgresql://postgres:aip@127.0.0.1:5432/postgres")
CHROMA_HOST = os.environ.get("AI_PLATFORM_CHROMA_HOST", "127.0.0.1")

DIMENSION = 8
COUNT = 20


def reachable(host, port):
    """True when a TCP connection to host:port succeeds."""
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def url_port(url, default):
    """Host and port of a URL."""
    parsed = urllib.parse.urlparse(url if "//" in url else "//" + url)
    return parsed.hostname, parsed.port or default


def make_vectors():
    """20 deterministic, linearly independent vectors: one hot component plus a ramp."""
    vectors = []
    for i in range(COUNT):
        vec = [0.05 * (i + 1)] * DIMENSION
        vec[i % DIMENSION] += 1.0 + i / COUNT
        vectors.append(vec)
    return vectors


# name -> (adapter class, config factory, (host, port) the server listens on or None)
CASES = {
    "chroma-memory": (ChromaDBAdapter, lambda c: {"collection": c}, None),
    "chroma-server": (ChromaDBAdapter,
                      lambda c: {"collection": c, "host": CHROMA_HOST, "port": 8000},
                      (CHROMA_HOST, 8000)),
    "faiss": (FAISSAdapter, lambda c: {}, None),
    "qdrant": (QdrantAdapter, lambda c: {"url": QDRANT_URL, "collection": c},
               url_port(QDRANT_URL, 6333)),
    "weaviate": (WeaviateAdapter, lambda c: {"url": WEAVIATE_URL, "collection": c},
                 url_port(WEAVIATE_URL, 8080)),
    "milvus": (MilvusAdapter, lambda c: {"uri": MILVUS_URI, "collection": c},
               url_port(MILVUS_URI, 19530)),
    "pgvector": (PGVectorAdapter, lambda c: {"dsn": PGVECTOR_DSN, "table": c},
                 url_port(PGVECTOR_DSN.split("@")[-1].split("/")[0], 5432)),
}


@pytest.mark.parametrize("name", sorted(CASES))
def test_vectordb_roundtrip(name):
    """connect, insert 20, search top-5, filter, delete, disconnect."""
    cls, config, endpoint = CASES[name]
    if endpoint and not reachable(*endpoint):
        pytest.skip(f"{name}: no server at {endpoint[0]}:{endpoint[1]}")

    collection = "aip_" + uuid.uuid4().hex[:10]
    adapter = cls()
    adapter.connect(config(collection))
    try:
        vectors = make_vectors()
        metadata = [{"id": f"v{i:02d}", "color": "red" if i % 2 == 0 else "blue", "n": i}
                    for i in range(COUNT)]
        adapter.insert(vectors, metadata)
        assert adapter.last_insert_ids == [m["id"] for m in metadata]

        # top-5: the stored vector itself is the best hit, scores never increase
        hits = adapter.search(vectors[3], top_k=5)
        assert len(hits) == 5
        assert hits[0]["id"] == "v03"
        assert hits[0]["score"] == pytest.approx(1.0, abs=1e-3)
        assert hits[0]["metadata"]["color"] == "blue"
        assert [h["score"] for h in hits] == sorted((h["score"] for h in hits), reverse=True)

        # filter: only red records (even n), all ten of them reachable
        red = adapter.search(vectors[3], top_k=COUNT, where={"color": "red"})
        assert len(red) == 10
        assert all(h["metadata"]["color"] == "red" for h in red)
        assert {h["id"] for h in red} == {f"v{i:02d}" for i in range(0, COUNT, 2)}
        both = adapter.search(vectors[3], top_k=COUNT, where={"color": "blue", "n": 3})
        assert [h["id"] for h in both] == ["v03"]

        # delete: the record disappears, unknown ids are ignored
        adapter.delete(["v03", "does-not-exist"])
        after = adapter.search(vectors[3], top_k=COUNT)
        assert len(after) == COUNT - 1
        assert "v03" not in {h["id"] for h in after}
    finally:
        adapter.disconnect()
