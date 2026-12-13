"""Haystack RAG adapter (Haystack 2.x, package ``haystack-ai``).

Retrieval uses Haystack's ``InMemoryDocumentStore`` with the
``InMemoryBM25Retriever`` - keyword retrieval that needs no embedding model
- or any document store / retriever pair passed in. Answers are generated
by a platform LLM adapter (``llm``), exactly as in NativeRAGAdapter.

Configuration (on top of NativeRAGAdapter's shared keys):

    document_store   a Haystack document store; default InMemoryDocumentStore
    retriever        a component whose ``run(query=..., top_k=...)`` returns
                     ``{"documents": [...]}``; default InMemoryBM25Retriever
    embedder         platform Embedder or spec string (e.g. "ollama:bge-m3"):
                     documents are stored with embeddings and retrieved with
                     InMemoryEmbeddingRetriever - needed for cross-lingual
                     questions, where BM25 finds nothing

Verified live with haystack-ai 3.2.0 (BM25 and embedding retrieval, see
``doc/report/benchmarks``); unit tests cover the calls through a fake module.
Previously a stub returning a fabricated answer; the class name and
the RAGAdapter methods are unchanged.
"""

from typing import Any, Dict, List

from ai_platform.common.rag.native_rag_adapter import NativeRAGAdapter, RAGError


class HaystackRAGAdapter(NativeRAGAdapter):
    """RAG on a Haystack document store and retriever."""

    STACK = "haystack"

    def __init__(self):
        super().__init__()
        self._store = None
        self._retriever = None
        self._document_cls = None

    def _setup(self, config: Dict[str, Any]) -> None:
        try:
            from haystack import Document  # pylint: disable=import-outside-toplevel
            from haystack.document_stores.in_memory import (  # pylint: disable=import-outside-toplevel
                InMemoryDocumentStore,
            )
            from haystack.components.retrievers.in_memory import (  # pylint: disable=import-outside-toplevel
                InMemoryBM25Retriever,
            )
        except ImportError as exc:
            raise RAGError("HaystackRAGAdapter requires: pip install haystack-ai") from exc
        self._document_cls = Document
        self._store = config.get("document_store") or InMemoryDocumentStore()
        embedder = config.get("embedder")
        if embedder is not None and config.get("retriever") is None:
            from haystack.components.retrievers.in_memory import (  # pylint: disable=import-outside-toplevel
                InMemoryEmbeddingRetriever,
            )
            from ai_platform.common.rag.embedder import create_embedder  # pylint: disable=import-outside-toplevel
            self.embedder = create_embedder(embedder) if isinstance(embedder, str) else embedder
            self._retriever = InMemoryEmbeddingRetriever(document_store=self._store)
            return
        self._retriever = config.get("retriever") or InMemoryBM25Retriever(
            document_store=self._store)

    def ingest(self, documents: List[Dict[str, Any]]) -> None:
        """Chunk documents and write them to the document store."""
        self._require()
        texts, metadata = self.chunk_documents(documents)
        if texts:
            if self.embedder is None:
                self._store.write_documents([
                    self._document_cls(id=m["id"], content=t, meta=m)
                    for t, m in zip(texts, metadata)])
            else:
                self._store.write_documents([
                    self._document_cls(id=m["id"], content=t, meta=m, embedding=v)
                    for t, m, v in zip(texts, metadata, self.embedder.embed(texts))])

    def _retrieve(self, question: str, top_k: int) -> List[Dict[str, Any]]:
        if self.embedder is not None:
            found = self._retriever.run(query_embedding=self.embedder.embed_one(question),
                                        top_k=top_k).get("documents", [])
        else:
            found = self._retriever.run(query=question, top_k=top_k).get("documents", [])
        return [self.make_source(doc.id, doc.score, {**(doc.meta or {}), "text": doc.content})
                for doc in found]

    def _teardown(self) -> None:
        self._store = self._retriever = None
