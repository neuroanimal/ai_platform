"""FastAPI server exposing the ai_algorithms operations over HTTP.

    python -m ai_platform.backend.ui_layer.rest.ai_algorithms_api_server
    python -m ai_platform.backend.ui_layer.rest.ai_algorithms_api_server --port 8800

SECURITY: by default THERE IS NO AUTHENTICATION. Anyone who can reach the port
can run OCR, translation and the other operations on this machine and use its
CPU and models. The server therefore binds to 127.0.0.1 by default.
Optional API keys: when ``AIP_REST_API_KEY`` is set (one key, or several separated by commas),
EVERY request (including ``/docs``) must carry the header ``X-API-Key``: no header gives HTTP
401 (with ``WWW-Authenticate``), a wrong key gives HTTP 403. Keys are compared in constant
time and the variable is read on each request.
Rate limit: an in-memory token bucket per client address, ``AIP_REST_RATE_LIMIT`` requests per
minute (default 600, 0 = off) with a burst of ``AIP_REST_RATE_BURST`` (default min(rate, 60));
beyond it HTTP 429 with ``Retry-After``. Request bodies above ``AIP_MAX_UPLOAD_MB`` plus 1 MB
are refused with 413 before they are read; chunked bodies with 411.
CORS is OFF unless ``AIP_REST_CORS_ORIGINS`` lists origins (``*`` is refused).
A key is a minimal protection (no TLS): still do not expose the
port on a public address without a reverse proxy that terminates TLS.
Uploads are limited to ``AIP_MAX_UPLOAD_MB`` (default 50, HTTP 413 above) and error
messages are passed through ``redact``. Uploaded files are written to a temporary file that is
removed after the call;
``/kg-query`` takes the Turtle graph as an upload and never reads a path of the
server's filesystem.

Endpoints (the same operations as ``ai_algorithms_cli``, logic in
``ai_algorithms.operations``): POST /ocr (multipart upload), /translate,
/zero-shot, /keywords, /analyze, POST /kg-query (multipart upload), /greedy,
/knapsack, /lcs, /viterbi, /perceptron, /rnn, /simclr, /pii, POST /clip (multipart
upload of images), POST /documents (multipart upload), GET /methods.
Interactive OpenAPI documentation: ``/docs``. A failing operation (missing model
or library, bad file) is answered with HTTP 422 and a message, not a crash.
"""

import argparse
import hmac
import math
import os
import tempfile
import threading
import time
from typing import Any, Callable, Dict, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from ai_platform.backend.service_layer.ai_algorithms import operations
from ai_platform.common.util.safe_input import max_upload_bytes, read_upload, redact

app = FastAPI(
    title="ai_algorithms API",
    description="OCR, translation, zero-shot, keywords, linguistic analysis, "
                "knowledge-graph queries and more. No authentication unless "
                "AIP_REST_API_KEY is set (then X-API-Key is required): local use.")

_EXPECTED_ERRORS = (ValueError, ImportError, OSError, RuntimeError)
API_KEY_ENV = "AIP_REST_API_KEY"


RATE_LIMIT_ENV = "AIP_REST_RATE_LIMIT"      # requests per minute and client; 0 switches it off
RATE_BURST_ENV = "AIP_REST_RATE_BURST"      # bucket size (default: the per-minute rate, at most 60)
DEFAULT_RATE_LIMIT = 600.0
CORS_ENV = "AIP_REST_CORS_ORIGINS"          # comma-separated origins; unset = CORS off
BODY_OVERHEAD_BYTES = 1024 * 1024           # multipart framing and form fields on top of the file limit


def configured_keys() -> List[str]:
    """Keys accepted from ``AIP_REST_API_KEY``: comma-separated, blanks ignored (read on each call)."""
    return [k.strip() for k in os.environ.get(API_KEY_ENV, "").split(",") if k.strip()]


def key_is_valid(given: str, keys: List[str]) -> bool:
    """Constant-time check of ``given`` against every key (no early exit on the first match)."""
    given_bytes = given.encode("utf-8")
    matched = False
    for key in keys:
        matched |= hmac.compare_digest(given_bytes, key.encode("utf-8"))
    return matched


class TokenBucket:
    """In-memory token bucket: ``rate`` tokens per second, at most ``burst`` stored."""

    def __init__(self, rate: float, burst: float, now: float):
        """Start full at time ``now`` (seconds, any monotonic origin)."""
        self.rate = rate
        self.burst = burst
        self.tokens = burst
        self.stamp = now

    def take(self, now: float) -> float:
        """Take one token; return 0.0 when granted, else the seconds to wait for the next one."""
        self.tokens = min(self.burst, self.tokens + (now - self.stamp) * self.rate)
        self.stamp = now
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return 0.0
        return (1.0 - self.tokens) / self.rate


_BUCKETS: Dict[str, TokenBucket] = {}
_BUCKETS_LOCK = threading.Lock()
_MAX_CLIENTS = 10000        # bound the memory: forget idle clients above this


def _env_float(name: str, default: float) -> float:
    """A non-negative float from the environment; the default on a missing or bad value."""
    try:
        value = float(os.environ.get(name, default))
    except ValueError:
        return default
    return value if value >= 0 else default


def rate_limit_wait(client: str, now: Optional[float] = None) -> float:
    """Seconds the client must wait (0.0 = allowed). The limit is read from the environment."""
    per_minute = _env_float(RATE_LIMIT_ENV, DEFAULT_RATE_LIMIT)
    if per_minute <= 0:
        return 0.0
    rate = per_minute / 60.0
    burst = max(1.0, _env_float(RATE_BURST_ENV, min(per_minute, 60.0)))
    now = time.monotonic() if now is None else now
    with _BUCKETS_LOCK:
        bucket = _BUCKETS.get(client)
        if bucket is None or bucket.rate != rate or bucket.burst != burst:
            if len(_BUCKETS) >= _MAX_CLIENTS:
                _BUCKETS.clear()
            bucket = _BUCKETS[client] = TokenBucket(rate, burst, now)
        return bucket.take(now)


@app.middleware("http")
async def guard_request(request: Request, call_next):  # pylint: disable=too-many-return-statements
    """Rate limit, then body size limit, then the API key (401 missing, 403 wrong).

    The rate limit comes first so that guessing keys is throttled too. The size check uses
    ``Content-Length`` (chunked bodies are refused with 411): it is the limit of
    ``AIP_MAX_UPLOAD_MB`` plus a megabyte for the multipart framing, so it agrees with
    ``read_upload``, which still counts the file itself.
    """
    client = request.client.host if request.client else "unknown"
    wait = rate_limit_wait(client)
    if wait > 0:
        return JSONResponse({"detail": "rate limit exceeded"}, status_code=429,
                            headers={"Retry-After": str(max(1, math.ceil(wait)))})
    if request.method in ("POST", "PUT", "PATCH"):
        length = request.headers.get("content-length")
        if length is None and "chunked" in request.headers.get("transfer-encoding", "").lower():
            return JSONResponse({"detail": "chunked request bodies are not accepted"},
                                status_code=411)
        if length is not None:
            try:
                size = int(length)
            except ValueError:
                return JSONResponse({"detail": "bad Content-Length"}, status_code=400)
            if size > max_upload_bytes() + BODY_OVERHEAD_BYTES:
                return JSONResponse({"detail": "request body too large"}, status_code=413)
    keys = configured_keys()
    if keys:
        given = request.headers.get("x-api-key", "")
        if not given:
            return JSONResponse({"detail": "missing X-API-Key"}, status_code=401,
                                headers={"WWW-Authenticate": "ApiKey"})
        if not key_is_valid(given, keys):
            return JSONResponse({"detail": "wrong X-API-Key"}, status_code=403)
    return await call_next(request)


def configure_cors(target: FastAPI, origins_text: Optional[str]) -> bool:
    """Add CORS to ``target`` for the listed origins only; none listed means CORS stays off.

    ``*`` is refused: a wildcard would let any web page the user visits call this local server.
    """
    origins = [o.strip() for o in (origins_text or "").split(",") if o.strip()]
    if not origins:
        return False
    if "*" in origins:
        raise ValueError(f"{CORS_ENV}: '*' is not accepted, list the origins")
    target.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False,
                          allow_methods=["GET", "POST"], allow_headers=["X-API-Key", "Content-Type"])
    return True


configure_cors(app, os.environ.get(CORS_ENV))


def _run(name: str, func: Callable[..., Dict[str, Any]], *args) -> Dict[str, Any]:
    """Call an operation; turn the expected failures into HTTP 422 with a clear message."""
    try:
        return func(*args)
    except _EXPECTED_ERRORS as exc:
        raise HTTPException(status_code=422,
                            detail=redact(f"{name}: {type(exc).__name__}: {exc}")) from exc


def _run_on_upload(name: str, upload: UploadFile, suffix: str,
                   func: Callable[..., Dict[str, Any]], *args) -> Dict[str, Any]:
    """Save the upload to a temporary file, call ``func(path, *args)``, delete the file."""
    # the name of the client is never used for the path: only its extension
    ext = os.path.splitext(upload.filename or "")[1].lower() or suffix
    try:
        data = read_upload(upload.file)      # size limit AIP_MAX_UPLOAD_MB (default 50)
    except ValueError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp.write(data)
        path = tmp.name
    try:
        return _run(name, func, path, *args)
    finally:
        os.unlink(path)


class TranslateRequest(BaseModel):
    """Body of POST /translate."""
    texts: List[str] = Field(min_length=1)
    source: str
    target: str
    backend: str = "marian"
    model: Optional[str] = None


class ZeroShotRequest(BaseModel):
    """Body of POST /zero-shot."""
    texts: List[str] = Field(min_length=1)
    labels: List[str] = Field(min_length=1)
    method: str = "embedding"
    multi_label: bool = False
    model: Optional[str] = None


class KeywordsRequest(BaseModel):
    """Body of POST /keywords."""
    text: str
    method: str = "yake"
    top_n: int = Field(default=10, ge=1)
    language: str = "pl"


class AnalyzeRequest(BaseModel):
    """Body of POST /analyze."""
    text: str
    language: str = "pl"


class GreedyRequest(BaseModel):
    """Body of POST /greedy."""
    X: List[List[float]]
    y: List[Any]
    n_features: Optional[int] = Field(default=None, ge=1)
    cv: int = Field(default=3, ge=2)
    min_gain: float = 0.0


class KnapsackRequest(BaseModel):
    """Body of POST /knapsack."""
    values: List[float] = Field(min_length=1)
    weights: List[float] = Field(min_length=1)
    capacity: float
    method: str = "dp"


class LcsRequest(BaseModel):
    """Body of POST /lcs."""
    a: str
    b: str


class ViterbiRequest(BaseModel):
    """Body of POST /viterbi."""
    observations: List[int] = Field(min_length=1)
    start_prob: List[float]
    trans_prob: List[List[float]]
    emit_prob: List[List[float]]


class PerceptronRequest(BaseModel):
    """Body of POST /perceptron."""
    X: List[List[float]]
    y: List[Any]
    predict: Optional[List[List[float]]] = None
    lr: float = 1.0
    max_epochs: int = Field(default=100, ge=1)


class RnnRequest(BaseModel):
    """Body of POST /rnn (X = list of sequences, each a list of feature vectors)."""
    X: List[Any]
    y: List[Any]
    predict: Optional[List[Any]] = None
    cell: str = "gru"
    hidden: int = Field(default=32, ge=1)
    epochs: int = Field(default=30, ge=1)
    seed: int = 0


class SimclrRequest(BaseModel):
    """Body of POST /simclr (X = images as nested lists)."""
    X: List[Any]
    epochs: int = Field(default=10, ge=1)
    embedding: int = Field(default=16, ge=1)
    seed: int = 0


class PiiRequest(BaseModel):
    """Body of POST /pii."""
    text: str
    language: str = "pl"
    anonymize: bool = False
    operator: str = "replace"
    entities: Optional[List[str]] = None


@app.post("/ocr")
def ocr(image: UploadFile = File(...), engine: str = Form("tesseract"),
        lang: str = Form("pol+eng"), handwriting: bool = Form(False),
        segment: bool = Form(False)) -> Dict[str, Any]:
    """Text of an uploaded image. engine: tesseract, easyocr or paddleocr; handwriting = TrOCR."""
    return _run_on_upload("ocr", image, ".png", operations.ocr,
                          engine, lang, handwriting, segment)


@app.post("/translate")
def translate(req: TranslateRequest) -> Dict[str, Any]:
    """Translate texts from source to target (ISO 639-1 codes). backend: marian or argos."""
    return _run("translate", operations.translate, req.texts, req.source, req.target,
                req.backend, req.model)


@app.post("/zero-shot")
def zero_shot(req: ZeroShotRequest) -> Dict[str, Any]:
    """Score every label for every text without training. method: embedding or nli."""
    return _run("zero-shot", operations.zero_shot, req.texts, req.labels, req.method,
                req.multi_label, req.model)


@app.post("/keywords")
def keywords(req: KeywordsRequest) -> Dict[str, Any]:
    """Keywords of a text, best first. method: yake or keybert."""
    return _run("keywords", operations.keywords, req.text, req.method, req.top_n,
                req.language)


@app.post("/analyze")
def analyze(req: AnalyzeRequest) -> Dict[str, Any]:
    """spaCy analysis (sentences, tokens, entities) and, for Polish, Morfeusz 2 forms."""
    return _run("analyze", operations.analyze, req.text, req.language)


@app.post("/kg-query")
def kg_query(ttl: UploadFile = File(...), sparql: str = Form(...)) -> Dict[str, Any]:
    """Load an uploaded Turtle file and run a SPARQL SELECT on it."""
    return _run_on_upload("kg-query", ttl, ".ttl", operations.kg_query, sparql)


@app.post("/greedy")
def greedy(req: GreedyRequest) -> Dict[str, Any]:
    """Greedy forward feature selection (logistic regression, cross-validated accuracy)."""
    return _run("greedy", operations.greedy_select, req.X, req.y, req.n_features, req.cv,
                req.min_gain)


@app.post("/knapsack")
def knapsack(req: KnapsackRequest) -> Dict[str, Any]:
    """0/1 knapsack. method: dp (exact, integer weights) or greedy."""
    return _run("knapsack", operations.knapsack, req.values, req.weights, req.capacity,
                req.method)


@app.post("/lcs")
def lcs(req: LcsRequest) -> Dict[str, Any]:
    """Longest common subsequence of two strings."""
    return _run("lcs", operations.lcs, req.a, req.b)


@app.post("/viterbi")
def viterbi(req: ViterbiRequest) -> Dict[str, Any]:
    """Most probable hidden-state path of an HMM."""
    return _run("viterbi", operations.viterbi, req.observations, req.start_prob,
                req.trans_prob, req.emit_prob)


@app.post("/perceptron")
def perceptron(req: PerceptronRequest) -> Dict[str, Any]:
    """Train a Rosenblatt perceptron; optionally classify the rows of ``predict``."""
    return _run("perceptron", operations.perceptron, req.X, req.y, req.predict, req.lr,
                req.max_epochs)


@app.post("/rnn")
def rnn(req: RnnRequest) -> Dict[str, Any]:
    """Train an RNN / GRU / LSTM sequence classifier (needs torch)."""
    return _run("rnn", operations.rnn, req.X, req.y, req.predict, req.cell, req.hidden,
                req.epochs, req.seed)


@app.post("/simclr")
def simclr(req: SimclrRequest) -> Dict[str, Any]:
    """SimCLR pre-training on unlabelled images; returns the loss history and embeddings."""
    return _run("simclr", operations.simclr, req.X, req.epochs, req.embedding, req.seed)


@app.post("/pii")
def pii(req: PiiRequest) -> Dict[str, Any]:
    """Detect personal data in a text, or anonymise it (``anonymize`` true)."""
    return _run("pii", operations.pii, req.text, req.language, req.anonymize, req.operator,
                req.entities)


@app.post("/clip")
def clip(images: List[UploadFile] = File(...), labels: str = Form(""), query: str = Form(""),
         top_k: int = Form(5), model: str = Form("")) -> Dict[str, Any]:
    """CLIP on uploaded images: ``labels`` (comma-separated) classifies, ``query`` searches."""
    paths: List[str] = []
    try:
        for upload in images:
            ext = os.path.splitext(upload.filename or "")[1].lower() or ".png"
            try:
                data = read_upload(upload.file)
            except ValueError as exc:
                raise HTTPException(status_code=413, detail=str(exc)) from exc
            with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
                tmp.write(data)
                paths.append(tmp.name)
        wanted = [x.strip() for x in labels.split(",") if x.strip()] or None
        return _run("clip", operations.clip, paths, wanted, query or None, top_k, model or None)
    finally:
        for path in paths:
            os.unlink(path)


@app.post("/documents")
def documents(document: UploadFile = File(...)) -> Dict[str, Any]:
    """Convert an uploaded document (PDF, DOCX, XLSX, PPTX, HTML) to Markdown."""
    return _run_on_upload("documents", document, ".pdf", operations.documents)


@app.get("/methods")
def methods() -> Dict[str, List[str]]:
    """All methods of the ai_algorithms API, grouped by category."""
    # pylint: disable-next=import-outside-toplevel
    from ai_platform.backend.service_layer.ai_algorithms.ai_algorithms_api import AIAlgorithmsAPI
    return AIAlgorithmsAPI().get_available_methods()


def main(argv: Optional[list] = None) -> None:
    """Run the server with uvicorn; 127.0.0.1 unless --host says otherwise."""
    import uvicorn  # pylint: disable=import-outside-toplevel
    parser = argparse.ArgumentParser(description=__doc__.split("\n", maxsplit=1)[0])
    parser.add_argument("--host", default="127.0.0.1",
                        help="bind address (default 127.0.0.1; set AIP_REST_API_KEY "
                             "to require an X-API-Key header, otherwise NO authentication)")
    parser.add_argument("--port", type=int, default=8800)
    args = parser.parse_args(argv)
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
