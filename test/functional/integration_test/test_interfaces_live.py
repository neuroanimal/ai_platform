"""Live tests of the interfaces: MCP over stdio, the chat agent with a real model, Streamlit OCR.

Each test skips by itself when its dependency (mcp, Ollama model, Tesseract, Streamlit)
is missing.
"""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel
import asyncio
import io
import json
import os
import shutil
import sys
import urllib.request

import pytest

CODE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
APP = os.path.join(CODE_ROOT, "code", "backend", "ui_layer", "web", "streamlit_app",
                   "ai_algorithms_app.py")
CHAT_MODEL = "qwen3:4b-instruct"
TEXT = "Sztuczna inteligencja zmienia sposób pracy z dokumentami i bankami."


def _ollama_has(model: str) -> bool:
    """True when the local Ollama server lists ``model``."""
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=3) as resp:
            names = [m["name"] for m in json.load(resp)["models"]]
    except OSError:
        return False
    return model in names


def test_mcp_server_over_stdio():
    """Spawn the server as a subprocess and talk to it with the official ``mcp`` client."""
    pytest.importorskip("yake")
    mcp = pytest.importorskip("mcp")
    from mcp.client.stdio import stdio_client

    params = mcp.StdioServerParameters(
        command=sys.executable,
        args=["-m", "ai_platform.backend.ui_layer.mcp.ai_algorithms_mcp_server"],
        env={**os.environ, "OMP_NUM_THREADS": "2", "TF_CPP_MIN_LOG_LEVEL": "3"})

    async def go():
        async with stdio_client(params) as (read, write):
            async with mcp.ClientSession(read, write) as session:
                await session.initialize()
                names = {t.name for t in (await session.list_tools()).tools}
                kw = await session.call_tool("keywords", {"text": TEXT, "top_n": 3,
                                                          "language": "pl"})
                methods = await session.call_tool("available_methods", {})
                return names, kw, methods

    names, kw, methods = asyncio.run(asyncio.wait_for(go(), 120))
    assert {"keywords", "available_methods", "ocr", "translate"} <= names
    for result in (kw, methods):  # mcp 1.x: isError / structuredContent; mcp 2.x: snake_case
        assert not getattr(result, "is_error", getattr(result, "isError", False)), result
    structured = [getattr(r, "structured_content", getattr(r, "structuredContent", None))
                  for r in (kw, methods)]
    assert structured[0]["keywords"], kw
    assert structured[1]


def test_chat_agent_calls_keywords_tool_with_real_model():
    """A real local model drives the chat agent and calls ``extract_keywords``."""
    pytest.importorskip("yake")
    if not _ollama_has(CHAT_MODEL):
        pytest.skip(f"{CHAT_MODEL} is not served by the local Ollama")
    from ai_platform.backend.service_layer.macro.chat.chat_service import ChatService, Skills

    service = ChatService(skills=Skills(algorithms=True), max_seconds=240)
    try:
        events = list(service.answer({
            "model": f"ollama:{CHAT_MODEL}", "mode": "agent", "temperature": 0,
            "messages": [{"role": "user", "content":
                          "Use the extract_keywords tool on this text (language pl, top_n 3) "
                          f"and tell me the keywords: {TEXT}"}]}))
    finally:
        service.close()
    errors = [e for e in events if e["type"] == "error"]
    assert not errors, errors
    trace = next(e for e in events if e["type"] == "trace")
    assert "extract_keywords" in trace["tools_used"], trace


def _png_with_text(text: str) -> bytes:
    """A white PNG with large black text, readable by Tesseract."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.load_default(size=48)
    image = Image.new("RGB", (900, 140), "white")
    ImageDraw.Draw(image).text((20, 40), text, fill="black", font=font)
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


def test_streamlit_ocr_page_reads_uploaded_image():
    """AppTest injects the upload; the page runs real Tesseract on it."""
    pytest.importorskip("pytesseract")
    pytest.importorskip("PIL")
    if shutil.which("tesseract") is None:
        pytest.skip("tesseract binary not installed")
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(APP, default_timeout=120).run()
    assert not app.exception
    app.get("file_uploader")[0].set_value(
        ("hello.png", _png_with_text("Hello world 2026"), "image/png")).run()
    assert not app.exception
    app.button[0].click().run()
    assert not app.exception, app.exception
    assert not app.error, [e.value for e in app.error]
    text = app.text_area[0].value.lower()
    assert "hello" in text and "world" in text


# --- every algorithm tool driven by a real model (task 69) ---------------------------------

TOOL_TIMINGS = {}


def _run_agent(prompt: str, workspace=None):
    """Run the chat agent once; return (tools_used, calls, answer, seconds)."""
    import time
    from ai_platform.backend.service_layer.macro.chat.chat_service import ChatService, Skills

    service = ChatService(skills=Skills(algorithms=True, workspace=workspace), max_seconds=240)
    start = time.perf_counter()
    try:
        events = list(service.answer({
            "model": f"ollama:{CHAT_MODEL}", "mode": "agent", "temperature": 0,
            "messages": [{"role": "user", "content": prompt}]}))
    finally:
        service.close()
    seconds = round(time.perf_counter() - start, 1)
    errors = [e for e in events if e["type"] == "error"]
    assert not errors, errors
    trace = next(e for e in events if e["type"] == "trace")
    calls = [c for s in trace["steps"] for c in s["tool_calls"]]
    answer = "".join(e["text"] for e in events if e["type"] == "delta")
    return trace["tools_used"], calls, answer, seconds


def _need_model():
    """Skip when the chat model is not served."""
    if not _ollama_has(CHAT_MODEL):
        pytest.skip(f"{CHAT_MODEL} is not served by the local Ollama")


def _record(tool, used, ok, seconds):
    """Print the per-tool result line (shown with ``pytest -s``)."""
    TOOL_TIMINGS[tool] = (tool in used, ok, seconds)
    print(f"TOOLRESULT {tool}: called={tool in used} correct={ok} seconds={seconds}")


def test_chat_agent_translate_tool():
    pytest.importorskip("transformers")
    _need_model()
    used, _, answer, sec = _run_agent(
        "Use the translate_text tool to translate from pl to en: Dzień dobry, jak się masz?")
    ok = "how are you" in answer.lower()
    _record("translate_text", used, ok, sec)
    assert "translate_text" in used and ok, answer


def test_chat_agent_classify_tool():
    pytest.importorskip("sentence_transformers")
    _need_model()
    used, _, answer, sec = _run_agent(
        "Use the classify_text tool on the text 'Drużyna wygrała mecz 3:1.' with labels "
        "ekonomia, sport, polityka. Which label won?")
    ok = "sport" in answer.lower()
    _record("classify_text", used, ok, sec)
    assert "classify_text" in used and ok, answer


def test_chat_agent_analyze_tool():
    pytest.importorskip("spacy")
    _need_model()
    used, _, answer, sec = _run_agent(
        "Use the analyze_text tool (language pl) on 'Koty piją mleko.' and give the lemma "
        "of the word 'piją'.")
    ok = "pić" in answer.lower()
    _record("analyze_text", used, ok, sec)
    assert "analyze_text" in used and ok, answer


def test_chat_agent_pii_tool():
    pytest.importorskip("presidio_analyzer")
    _need_model()
    used, _, answer, sec = _run_agent(
        "Use the detect_pii tool (language en) on this text and list what it found: "
        "Write to jan.kowalski@example.com.")
    ok = "email" in answer.lower() or "e-mail" in answer.lower() or "jan.kowalski" in answer
    _record("detect_pii", used, ok, sec)
    assert "detect_pii" in used and ok, answer


def test_chat_agent_ocr_tool(tmp_path):
    pytest.importorskip("pytesseract")
    if not shutil.which("tesseract"):
        pytest.skip("tesseract is not installed")
    _need_model()
    (tmp_path / "scan.png").write_bytes(_png_with_text("Hello OCR 2026"))
    used, calls, answer, sec = _run_agent(
        "Use the ocr_image tool on the file scan.png and tell me the text it contains.",
        workspace=str(tmp_path))
    ok = "2026" in answer
    _record("ocr_image", used, ok, sec)
    assert "ocr_image" in used and ok, (calls, answer)


def test_chat_agent_documents_tool(tmp_path):
    pytest.importorskip("markitdown")
    _need_model()
    (tmp_path / "page.html").write_text("<h1>Zebra Report</h1><p>Quarterly numbers.</p>")
    used, _, answer, sec = _run_agent(
        "Use the document_to_markdown tool on page.html and tell me the title heading.",
        workspace=str(tmp_path))
    ok = "zebra report" in answer.lower()
    _record("document_to_markdown", used, ok, sec)
    assert "document_to_markdown" in used and ok, answer
