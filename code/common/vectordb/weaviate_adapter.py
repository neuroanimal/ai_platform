"""Weaviate vector database adapter implementation.

REST + GraphQL API (Weaviate 1.x) through the stdlib HTTP client - no SDK.
The collection ("class") is created with ``vectorizer: none`` so the vectors
passed to ``insert`` are stored as given.

Configuration:

    url          default "http://127.0.0.1:8080"
    collection   class name, default "AiPlatform" (Weaviate capitalizes it)
    metric       "cosine" (default), "l2" (l2-squared) or "ip" (dot)
    api_key / api_key_env    Bearer token for Weaviate Cloud or API-key auth

Weaviate reports distances: cosine 1 - cos, l2-squared d^2, dot -dot; they
are converted to the package-wide higher-is-better score. Record ids are
mapped to deterministic UUIDv5 object ids; the original id and the
metadata (as JSON text) are stored as properties.

Previously a stub returning a constant score; the class name and the
VectorDBAdapter methods are unchanged.
"""

# Adapters share the same contract and validation steps by design.
# pylint: disable=duplicate-code,too-many-instance-attributes

import json
import os
import uuid
from typing import Any, Dict, List, Optional

from ai_platform.common.util.http_json_client import HttpJsonClient, HttpJsonError, HttpStatusError
from ai_platform.common.vectordb.base import VectorDBAdapter
from ai_platform.common.vectordb.vector_store_support import (
    VectorDBError,
    VectorDBNotConnectedError,
    assign_ids,
    check_metric,
    check_where,
    hit,
    validate_batch,
    validate_query,
)

_DISTANCE = {"cosine": "cosine", "l2": "l2-squared", "ip": "dot"}
_DATA_TYPE = {bool: "boolean", int: "int", float: "number", str: "text"}
_WHERE_VALUE = {bool: "valueBoolean", int: "valueInt", float: "valueNumber", str: "valueText"}
_ID_NAMESPACE = uuid.UUID("0b8a8d4e-3f2c-4f39-9d0a-5e7c2b1a9f10")


class WeaviateAdapter(VectorDBAdapter):
    """Adapter for Weaviate."""

    def __init__(self):
        """Initialize Weaviate adapter."""
        self.connected = False
        self.metric = "cosine"
        self.collection = "AiPlatform"
        self.last_insert_ids: List[str] = []
        self._client: Optional[HttpJsonClient] = None
        self._count = 0
        self._props: set = set()

    def connect(self, config: Dict[str, Any]) -> None:
        """Create the client and the collection if it does not exist."""
        self.metric = check_metric(config.get("metric", "cosine"))
        name = config.get("collection", "AiPlatform")
        self.collection = name[:1].upper() + name[1:]
        api_key = config.get("api_key") or os.environ.get(config.get("api_key_env") or "")
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self._client = HttpJsonClient(config.get("url", "http://127.0.0.1:8080"),
                                      timeout=float(config.get("timeout", 60)), headers=headers)
        try:
            self._client.get(f"/v1/schema/{self.collection}")
        except HttpStatusError as exc:
            if exc.status != 404:
                raise VectorDBError(f"weaviate: {exc}") from exc
            self._call("POST", "/v1/schema", {
                "class": self.collection,
                "vectorizer": "none",
                "vectorIndexConfig": {"distance": _DISTANCE[self.metric]},
                "properties": [{"name": "record_id", "dataType": ["text"]},
                               {"name": "metadata_json", "dataType": ["text"]}],
            })
        except HttpJsonError as exc:
            raise VectorDBError(f"weaviate: {exc}") from exc
        schema = self._call("GET", f"/v1/schema/{self.collection}", None) or {}
        self._props = {p["name"] for p in schema.get("properties", [])}
        self.connected = True

    def insert(self, vectors: List[List[float]], metadata: List[Dict[str, Any]]) -> None:
        """Batch-insert objects with explicit vectors."""
        self._require()
        validate_batch(vectors, metadata, None)
        ids = assign_ids(metadata, self._count)
        for meta in metadata:
            self._ensure_properties(meta)
        answer = self._call("POST", "/v1/batch/objects", {"objects": [
            {"class": self.collection,
             "id": str(uuid.uuid5(_ID_NAMESPACE, record_id)),
             "vector": list(map(float, vector)),
             "properties": {"record_id": record_id, "metadata_json": json.dumps(meta),
                            **{self._prop(k): v for k, v in meta.items()
                               if isinstance(v, (str, int, float, bool))}}}
            for record_id, vector, meta in zip(ids, vectors, metadata)
        ]})
        errors = [o["result"]["errors"] for o in (answer or [])
                  if isinstance(o, dict) and (o.get("result") or {}).get("errors")]
        if errors:
            raise VectorDBError(f"weaviate: batch insert failed: {errors[:3]}")
        self._count += len(ids)
        self.last_insert_ids = ids

    def search(self, query_vector: List[float], top_k: int,
               where: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """nearVector GraphQL query (``where``: metadata equality filter)."""
        self._require()
        validate_query(query_vector, None, top_k)
        flt = check_where(where)
        vector = ",".join(repr(float(x)) for x in query_vector)
        query = (f"{{ Get {{ {self.collection}(nearVector: {{vector: [{vector}]}}, "
                 f"limit: {int(top_k)}{self._where_graphql(flt)}) "
                 "{ record_id metadata_json _additional { distance } } } }")
        answer = self._call("POST", "/v1/graphql", {"query": query})
        if answer.get("errors"):
            raise VectorDBError(f"weaviate: {answer['errors']}")
        results = []
        for item in (answer.get("data") or {}).get("Get", {}).get(self.collection) or []:
            distance = float(item["_additional"]["distance"])
            results.append(hit(item["record_id"], self._score(distance),
                               json.loads(item.get("metadata_json") or "{}")))
        return results

    def delete(self, ids: List[str]) -> None:
        """Delete objects by record id (unknown ids are ignored)."""
        self._require()
        for record_id in ids:
            try:
                self._client.request(
                    "DELETE", f"/v1/objects/{self.collection}/"
                    f"{uuid.uuid5(_ID_NAMESPACE, str(record_id))}", None)
            except HttpStatusError as exc:
                if exc.status != 404:
                    raise VectorDBError(f"weaviate: {exc}") from exc
            except HttpJsonError as exc:
                raise VectorDBError(f"weaviate: {exc}") from exc

    def disconnect(self) -> None:
        """Drop the client."""
        self._client = None
        self.connected = False

    @staticmethod
    def _prop(key: str) -> str:
        """Property name of a metadata key (prefixed: ``id`` etc. are reserved)."""
        return f"meta_{key}"

    def _ensure_properties(self, meta: Dict[str, Any]) -> None:
        """Declare a property per new scalar metadata key (exact-match text)."""
        for key, value in meta.items():
            name = self._prop(key)
            if name in self._props or not isinstance(value, (str, int, float, bool)):
                continue
            prop = {"name": name, "dataType": [_DATA_TYPE[type(value)]]}
            if isinstance(value, str):
                prop["tokenization"] = "field"
            try:
                self._call("POST", f"/v1/schema/{self.collection}/properties", prop)
            except VectorDBError as exc:
                # A concurrent writer may have created it already.
                if "already exists" not in str(exc):
                    raise
            self._props.add(name)

    def _where_graphql(self, flt: Dict[str, Any]) -> str:
        """GraphQL ``where`` argument (AND of equalities), or an empty string."""
        if not flt:
            return ""
        operands = []
        for key, value in flt.items():
            operands.append(f'{{path: ["{self._prop(key)}"], operator: Equal, '
                            f'{_WHERE_VALUE[type(value)]}: {json.dumps(value)}}}')
        return f", where: {{operator: And, operands: [{', '.join(operands)}]}}"

    def _score(self, distance: float) -> float:
        if self.metric == "cosine":
            return 1.0 - distance
        if self.metric == "ip":
            return -distance
        return -(max(distance, 0.0) ** 0.5)

    def _call(self, method: str, path: str, payload: Any):
        try:
            return self._client.request(method, path, payload).data
        except HttpJsonError as exc:
            raise VectorDBError(f"weaviate: {exc}") from exc

    def _require(self) -> None:
        if not self.connected or self._client is None:
            raise VectorDBNotConnectedError(type(self).__name__)
