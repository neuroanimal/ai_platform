"""FastAPI server exposing the ai_algorithms operations over HTTP.

    python -m ai_platform.backend.ui_layer.rest.ai_algorithms_api_server
    python -m ai_platform.backend.ui_layer.rest.ai_algorithms_api_server --port 8800

SECURITY: THERE IS NO AUTHENTICATION. Anyone who can reach the port can run
OCR, translation and the other operations on this machine and use its CPU and
models. The server therefore binds to 127.0.0.1 by default; do not bind it to
another address or put it behind a public proxy without adding authentication.
Uploaded files are written to a temporary file that is removed after the call;
``/kg-query`` takes the Turtle graph as an upload and never reads a path of the
server's filesystem.

Endpoints (the same operations as ``ai_algorithms_cli``, logic in
``ai_algorithms.operations``): POST /ocr (multipart upload), /translate,
/zero-shot, /keywords, /analyze, POST /kg-query (multipart upload), GET /methods.
Interactive OpenAPI documentation: ``/docs``. A failing operation (missing model
or library, bad file) is answered with HTTP 422 and a message, not a crash.
"""

import argparse
import os
import tempfile
from typing import Any, Callable, Dict, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from ai_platform.backend.service_layer.ai_algorithms import operations

app = FastAPI(
    title="ai_algorithms API",
    description="OCR, translation, zero-shot, keywords, linguistic analysis and "
                "knowledge-graph queries. NO AUTHENTICATION: local use only.")

_EXPECTED_ERRORS = (ValueError, ImportError, OSError, RuntimeError)


def _run(name: str, func: Callable[..., Dict[str, Any]], *args) -> Dict[str, Any]:
    """Call an operation; turn the expected failures into HTTP 422 with a clear message."""
    try:
        return func(*args)
    except _EXPECTED_ERRORS as exc:
        raise HTTPException(status_code=422,
                            detail=f"{name}: {type(exc).__name__}: {exc}") from exc


def _run_on_upload(name: str, upload: UploadFile, suffix: str,
                   func: Callable[..., Dict[str, Any]], *args) -> Dict[str, Any]:
    """Save the upload to a temporary file, call ``func(path, *args)``, delete the file."""
    # the name of the client is never used for the path: only its extension
    ext = os.path.splitext(upload.filename or "")[1].lower() or suffix
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp.write(upload.file.read())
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
                        help="bind address (default 127.0.0.1; there is NO authentication)")
    parser.add_argument("--port", type=int, default=8800)
    args = parser.parse_args(argv)
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
