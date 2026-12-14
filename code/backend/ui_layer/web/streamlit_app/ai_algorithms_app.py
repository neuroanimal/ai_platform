"""Streamlit app for the ai_algorithms operations and the chart adapters.

    streamlit run code/backend/ui_layer/web/streamlit_app/ai_algorithms_app.py

LOCAL ONLY, NO AUTHENTICATION: it binds to the address Streamlit is given
(default localhost) and anyone who can open the page can run OCR, translation
and the other models on this machine and upload files to it. Do not expose it.

Pages: OCR (upload an image), translation, zero-shot, keywords, linguistic
analysis, PII (detect or anonymise personal data), documents (upload to
Markdown) and charts. All but charts call the same functions as the command
line (``service_layer.ai_algorithms.operations``); the chart page draws with
the adapters of ``common.visualization``. A missing model or library is shown
as an error on the page, not as a crash. The app lives in the backend UI layer
and not under ``code/frontend`` because ``DEPENDENCY_RULES.md`` forbids the
frontend to import the backend.
"""
# pylint: disable=import-outside-toplevel

import os
import tempfile
from typing import Callable, Dict

import streamlit as st

from ai_platform.backend.service_layer.ai_algorithms import operations

PAGES = ("OCR", "Translation", "Zero-shot", "Keywords", "Linguistic analysis", "PII",
         "Documents", "Charts")
CHART_LIBRARIES = {
    "Altair (png)": ("altair_adapter", "AltairAdapter", ".png"),
    "Matplotlib (png)": ("matplotlib_adapter", "MatplotlibAdapter", ".png"),
    "Seaborn (png)": ("seaborn_adapter", "SeabornAdapter", ".png"),
    "Plotly (html)": ("plotly_adapter", "PlotlyAdapter", ".html"),
    "Bokeh (html)": ("bokeh_adapter", "BokehAdapter", ".html"),
}


def _run(action: Callable[[], Dict], label: str = "Run") -> Dict:
    """Run ``action`` on a button press; show a failure as an error. {} if nothing to show."""
    if not st.button(label):
        return {}
    try:
        with st.spinner("Working..."):
            return action()
    except Exception as exc:  # pylint: disable=broad-exception-caught
        st.error(f"{type(exc).__name__}: {exc}")
        return {}


def page_ocr() -> None:
    """OCR of an uploaded image."""
    st.header("OCR")
    upload = st.file_uploader("Image", type=["png", "jpg", "jpeg", "bmp", "tif", "tiff"])
    engine = st.selectbox("Engine", ["tesseract", "easyocr", "paddleocr"])
    lang = st.text_input("Tesseract languages", "pol+eng")
    handwriting = st.checkbox("Handwriting (TrOCR)")
    if upload is None:
        st.info("Upload an image to read.")
        return
    st.image(upload)

    def action() -> Dict:
        suffix = os.path.splitext(upload.name)[1] or ".png"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as handle:
            handle.write(upload.getvalue())
        try:
            return operations.ocr(handle.name, engine=engine, lang=lang, handwriting=handwriting)
        finally:
            os.unlink(handle.name)

    result = _run(action)
    if result:
        st.text_area("Text", result["text"], height=200)
        st.caption(f"engine: {result['engine']}, words: {len(result['words'])}")


def page_translation() -> None:
    """Machine translation."""
    st.header("Translation")
    text = st.text_area("Text", "Dzień dobry, jak się masz?")
    col1, col2, col3 = st.columns(3)
    source = col1.text_input("Source", "pl")
    target = col2.text_input("Target", "en")
    backend = col3.selectbox("Backend", ["marian", "argos"])
    result = _run(lambda: operations.translate([text], source, target, backend))
    if result:
        st.success("\n".join(result["translations"]))


def page_zero_shot() -> None:
    """Zero-shot classification."""
    st.header("Zero-shot")
    text = st.text_area("Text", "Bank podniósł stopy procentowe.")
    labels = st.text_input("Labels (comma-separated)", "sport,ekonomia,kultura")
    method = st.selectbox("Method", ["embedding", "nli"])
    multi = st.checkbox("Multi-label")
    wanted = [item.strip() for item in labels.split(",") if item.strip()]
    result = _run(lambda: operations.zero_shot([text], wanted, method, multi))
    if result:
        first = result["results"][0]
        st.success(f"Best label: {first['label']}")
        st.bar_chart(first["scores"])


def page_keywords() -> None:
    """Keyword extraction."""
    st.header("Keywords")
    text = st.text_area("Text", "Sztuczna inteligencja zmienia sposób pracy z dokumentami.")
    method = st.selectbox("Method", ["yake", "keybert"])
    top = st.number_input("Top N", 1, 50, 10)
    language = st.text_input("Language", "pl")
    result = _run(lambda: operations.keywords(text, method, int(top), language))
    if result:
        st.table(result["keywords"])


def page_analysis() -> None:
    """Linguistic analysis (spaCy and, for Polish, Morfeusz)."""
    st.header("Linguistic analysis")
    text = st.text_area("Text", "Ala ma kota.")
    language = st.selectbox("Language", ["pl", "en"])
    result = _run(lambda: operations.analyze(text, language))
    if result:
        st.subheader("Tokens")
        st.dataframe(result["tokens"])
        if result["entities"]:
            st.subheader("Entities")
            st.table(result["entities"])
        if result.get("morfeusz"):
            st.subheader("Morfeusz forms")
            st.dataframe(result["morfeusz"])


def page_pii() -> None:
    """Detect or anonymise personal data."""
    st.header("PII")
    text = st.text_area("Text", "Jan Kowalski, PESEL 44051401359, jan@example.com")
    col1, col2 = st.columns(2)
    language = col1.selectbox("Language", ["pl", "en"])
    mode = col2.selectbox("Mode", ["detect", "anonymize"])
    operator = st.selectbox("Operator", ["replace", "mask", "hash"]) \
        if mode == "anonymize" else "replace"
    result = _run(lambda: operations.pii(text, language, mode == "anonymize", operator))
    if result and "text" in result:
        st.success(result["text"])
    elif result:
        st.table(result["findings"])


def page_documents() -> None:
    """Uploaded document converted to Markdown."""
    st.header("Documents")
    upload = st.file_uploader("Document", type=["pdf", "docx", "xlsx", "pptx", "html", "htm"])
    if upload is None:
        st.info("Upload a document to convert to Markdown.")
        return

    def action() -> Dict:
        suffix = os.path.splitext(upload.name)[1] or ".pdf"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as handle:
            handle.write(upload.getvalue())
        try:
            return operations.documents(handle.name)
        finally:
            os.unlink(handle.name)

    result = _run(action, "Convert")
    if result:
        st.text_area("Markdown", result["markdown"], height=300)
        st.download_button("Download", result["markdown"].encode("utf-8"),
                           file_name="document.md")


def _parse_numbers(raw: str) -> list:
    """Numbers from a comma or space separated string."""
    return [float(item) for item in raw.replace(",", " ").split()]


def page_charts() -> None:
    """Chart of numbers with one of the visualization adapters."""
    import importlib
    st.header("Charts")
    raw = st.text_input("Values (y)", "1, 3, 2, 5, 4")
    plot_type = st.selectbox("Type", ["line", "bar", "scatter", "hist"])
    library = st.selectbox("Library", list(CHART_LIBRARIES))
    title = st.text_input("Title", "Chart")

    def action() -> Dict:
        module, class_name, extension = CHART_LIBRARIES[library]
        adapter = getattr(importlib.import_module(
            f"ai_platform.common.visualization.{module}"), class_name)()
        adapter.initialize({})
        adapter.plot(_parse_numbers(raw), plot_type, title=title)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "chart" + extension)
            adapter.save(path)
            with open(path, "rb") as handle:
                content = handle.read()
        adapter.shutdown()
        return {"extension": extension, "content": content}

    result = _run(action, "Draw")
    if not result:
        return
    if result["extension"] == ".png":
        st.image(result["content"])
    else:
        st.components.v1.html(result["content"].decode("utf-8"), height=480, scrolling=True)
    st.download_button("Download", result["content"], file_name="chart" + result["extension"])


RENDERERS = {"OCR": page_ocr, "Translation": page_translation, "Zero-shot": page_zero_shot,
             "Keywords": page_keywords, "Linguistic analysis": page_analysis,
             "PII": page_pii, "Documents": page_documents, "Charts": page_charts}


def main() -> None:
    """Page chooser in the sidebar and the chosen page."""
    st.set_page_config(page_title="AI Platform - ai_algorithms", layout="wide")
    st.sidebar.title("AI Platform")
    st.sidebar.warning("Local use only - no authentication.")
    RENDERERS[st.sidebar.radio("Page", PAGES)]()


main()
