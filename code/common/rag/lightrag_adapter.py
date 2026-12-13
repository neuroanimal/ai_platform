"""LightRAG adapter (graph RAG, package ``lightrag-hku``).

LightRAG indexes text into chunks *and* a knowledge graph (entities and
relations extracted by an LLM), and answers in ``local``, ``global``,
``hybrid``, ``mix`` or ``naive`` (chunks only) mode.

Configuration (on top of NativeRAGAdapter's shared keys):

    llm            platform LLMAdapter - REQUIRED, it extracts the graph at
                   ingest time and writes answers
    embedder       platform Embedder or spec string, e.g. "ollama:bge-m3"
                   (default HashingEmbedder; its ``dimension`` is used)
    working_dir    where LightRAG keeps its files (default: a temporary
                   directory removed on shutdown)
    mode           LightRAG query mode, default "hybrid"
    lightrag       extra keyword arguments for ``LightRAG(...)`` (dict)

Cost: every ingested chunk is an LLM call for graph extraction, so with a
small local model ingest is slow and the graph is noisy. ``mode="naive"``
retrieves like a plain vector RAG but still pays the extraction at ingest.
LightRAG is asynchronous; this adapter runs it on a private event loop and
presents the synchronous RAGAdapter interface.
"""

import asyncio
import shutil
import tempfile
from typing import Any, Dict, List

from ai_platform.common.rag.embedder import HashingEmbedder, create_embedder
from ai_platform.common.rag.native_rag_adapter import NativeRAGAdapter, RAGError


class LightRAGAdapter(NativeRAGAdapter):
    """Graph RAG on LightRAG."""

    STACK = "lightrag"

    def __init__(self):
        super().__init__()
        self._rag = None
        self._loop = None
        self._query_param = None
        self._workdir = None
        self._own_workdir = False
        self._mode = "hybrid"

    def _run(self, coroutine):
        """Run a coroutine on the adapter's private event loop."""
        return self._loop.run_until_complete(coroutine)

    def _setup(self, config: Dict[str, Any]) -> None:
        try:
            from lightrag import LightRAG, QueryParam  # pylint: disable=import-outside-toplevel
            from lightrag.utils import EmbeddingFunc  # pylint: disable=import-outside-toplevel
        except ImportError as exc:
            raise RAGError("LightRAGAdapter requires: pip install lightrag-hku") from exc
        if self.llm is None:
            raise RAGError("LightRAGAdapter needs 'llm': it extracts the graph at ingest")
        import numpy as np  # pylint: disable=import-outside-toplevel
        embedder = config.get("embedder") or HashingEmbedder()
        self.embedder = create_embedder(embedder) if isinstance(embedder, str) else embedder
        dimension = len(self.embedder.embed_one("dimension probe"))
        llm = self.llm

        async def llm_func(prompt, system_prompt=None, history_messages=None, **_ignored):
            messages = [{"role": "system", "content": system_prompt}] if system_prompt else []
            messages += list(history_messages or [])
            messages.append({"role": "user", "content": prompt})
            return await asyncio.to_thread(
                lambda: llm.chat_completion(messages, **self.settings["llm_params"]).text)

        async def embed_func(texts):
            return np.asarray(await asyncio.to_thread(self.embedder.embed, list(texts)),
                              dtype="float32")

        self._own_workdir = not config.get("working_dir")
        self._workdir = config.get("working_dir") or tempfile.mkdtemp(prefix="aip-lightrag-")
        self._mode = config.get("mode", "hybrid")
        self._loop = asyncio.new_event_loop()
        self._rag = LightRAG(
            working_dir=self._workdir, llm_model_func=llm_func,
            embedding_func=EmbeddingFunc(embedding_dim=dimension, func=embed_func),
            **config.get("lightrag", {}))
        self._query_param = QueryParam
        self._run(self._rag.initialize_storages())

    def ingest(self, documents: List[Dict[str, Any]]) -> None:
        """Insert whole documents; LightRAG chunks them and builds the graph."""
        self._require()
        for number, document in enumerate(documents):
            if not isinstance(document, dict) or not str(document.get("text", "")).strip():
                raise RAGError(f"document {number} needs a non-empty 'text'")
        ids = [str(d.get("id", f"doc{self._chunks}-{n}")) for n, d in enumerate(documents)]
        self._chunks += len(documents)
        self._run(self._rag.ainsert([str(d["text"]) for d in documents], ids=ids,
                                    file_paths=ids))

    def _retrieve(self, question: str, top_k: int) -> List[Dict[str, Any]]:
        param = self._query_param(mode=self._mode, top_k=top_k, chunk_top_k=top_k)
        data = self._run(self._rag.aquery_data(question, param)).get("data", {})
        sources = []
        for rank, chunk in enumerate(data.get("chunks", [])[:top_k]):
            path = chunk.get("file_path")
            sources.append(self.make_source(
                chunk.get("chunk_id", f"chunk{rank}"), 1.0 / (rank + 1),
                {"document_id": path if path not in (None, "unknown_source") else None,
                 "text": chunk.get("content", "")}))
        return sources

    def query(self, question: str, **kwargs) -> Dict[str, Any]:
        """Answer with LightRAG itself (graph plus chunks) in the configured mode."""
        self._require()
        top_k = kwargs.pop("top_k", None) or self.settings["top_k"]
        sources = self.retrieve(question, top_k)
        param = self._query_param(mode=self._mode, top_k=top_k, chunk_top_k=top_k)
        answer = self._run(self._rag.aquery(question, param))
        return {"stack": self.STACK, "answer": answer, "sources": sources,
                "finish_reason": None, "usage": {}}

    def _teardown(self) -> None:
        if self._rag is not None:
            self._run(self._rag.finalize_storages())
        if self._loop is not None:
            # LightRAG leaves worker tasks running; cancel them before closing the loop.
            pending = asyncio.all_tasks(self._loop)
            for task in pending:
                task.cancel()
            self._loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            self._loop.close()
        if self._own_workdir and self._workdir:
            shutil.rmtree(self._workdir, ignore_errors=True)
        self._rag = self._loop = None
