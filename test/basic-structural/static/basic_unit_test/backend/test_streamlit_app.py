"""Streamlit app of the ai_algorithms operations, driven offline with streamlit.testing.

The operations are replaced by fakes, so no model is needed; only the charts
page draws for real (Altair needs vl-convert-python for png).
"""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel,line-too-long
import os

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402  pylint: disable=wrong-import-position

from ai_platform.backend.service_layer.ai_algorithms import operations  # noqa: E402  pylint: disable=wrong-import-position

APP = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..", "code", "backend",
                   "ui_layer", "web", "streamlit_app", "ai_algorithms_app.py")


def _open(page):
    app = AppTest.from_file(os.path.abspath(APP), default_timeout=60).run()
    assert not app.exception
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception
    return app


def test_default_page_and_local_warning():
    app = AppTest.from_file(os.path.abspath(APP), default_timeout=60).run()
    assert not app.exception
    assert app.header[0].value == "OCR"
    assert "no authentication" in app.sidebar.warning[0].value


def test_translation_page_uses_operation(monkeypatch):
    monkeypatch.setattr(operations, "translate",
                        lambda texts, source, target, backend="marian": {"translations": ["Good day"]})
    app = _open("Translation")
    app.button[0].click().run()
    assert app.success[0].value == "Good day"


def test_keywords_page_shows_table(monkeypatch):
    monkeypatch.setattr(operations, "keywords", lambda *a, **k: {"keywords": [{"keyword": "ai", "score": 0.1}]})
    app = _open("Keywords")
    app.button[0].click().run()
    assert len(app.table) == 1


def test_zero_shot_page(monkeypatch):
    monkeypatch.setattr(operations, "zero_shot", lambda *a, **k: {"results": [
        {"text": "t", "label": "ekonomia", "scores": {"ekonomia": 0.9, "sport": 0.1}}]})
    app = _open("Zero-shot")
    app.button[0].click().run()
    assert "ekonomia" in app.success[0].value


def test_analysis_page(monkeypatch):
    monkeypatch.setattr(operations, "analyze", lambda *a, **k: {
        "tokens": [{"text": "Ala"}], "entities": [], "morfeusz": []})
    app = _open("Linguistic analysis")
    app.button[0].click().run()
    assert not app.exception and len(app.dataframe) == 1


def test_operation_failure_is_an_error_not_a_crash(monkeypatch):
    def boom(*_a, **_k):
        raise RuntimeError("model missing")
    monkeypatch.setattr(operations, "keywords", boom)
    app = _open("Keywords")
    app.button[0].click().run()
    assert not app.exception
    assert "model missing" in app.error[0].value


def test_charts_page_draws_html_for_real():
    pytest.importorskip("bokeh")
    app = _open("Charts")
    app.selectbox[1].set_value("Bokeh (html)")
    app.button[0].click().run()
    assert not app.exception and not app.error


@pytest.mark.parametrize("library,extension", [("altair_adapter.AltairAdapter", ".png"),
                                               ("altair_adapter.AltairAdapter", ".html"),
                                               ("bokeh_adapter.BokehAdapter", ".html")])
def test_installed_chart_libraries_render_a_file(tmp_path, library, extension):
    import importlib
    pytest.importorskip(library.split("_")[0])
    if extension == ".png":
        pytest.importorskip("vl_convert")
    module, name = library.split(".")
    adapter = getattr(importlib.import_module(f"ai_platform.common.visualization.{module}"), name)()
    adapter.initialize({})
    adapter.plot({"x": [1, 2, 3], "y": [3, 1, 2]}, "line", title="t")
    path = tmp_path / ("c" + extension)
    adapter.save(str(path))
    assert path.stat().st_size > 500


def test_pii_page_detect_and_anonymize(monkeypatch):
    monkeypatch.setattr(operations, "pii", lambda text, language, anonymize, operator: (
        {"text": "<EMAIL>"} if anonymize else {"findings": [{"entity_type": "EMAIL_ADDRESS"}]}))
    app = _open("PII")
    app.button[0].click().run()
    assert not app.exception and len(app.table) == 1
    app.selectbox[1].set_value("anonymize").run()
    app.button[0].click().run()
    assert not app.exception and app.success[0].value == "<EMAIL>"


def test_documents_page_without_upload_shows_hint():
    app = _open("Documents")
    assert not app.exception and app.header[0].value == "Documents"
    assert "Upload a document" in app.info[0].value
