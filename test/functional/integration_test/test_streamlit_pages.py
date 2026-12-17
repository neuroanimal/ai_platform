"""Streamlit pages driven with AppTest: the documents upload page (task 71).

Skips by itself when Streamlit or MarkItDown is missing.
"""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel
import os

import pytest

CODE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
APP = os.path.join(CODE_ROOT, "code", "backend", "ui_layer", "web", "streamlit_app",
                   "ai_algorithms_app.py")


def _documents_app():
    """AppTest of the app with the Documents page chosen in the sidebar."""
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(APP, default_timeout=120).run()
    assert not app.exception
    app.sidebar.radio[0].set_value("Documents").run()
    assert not app.exception
    return app


def test_documents_page_waits_for_upload():
    app = _documents_app()
    assert app.header[0].value == "Documents"
    assert any("Upload a document" in i.value for i in app.info)


def test_documents_page_converts_html_upload():
    pytest.importorskip("markitdown")
    app = _documents_app()
    html = b"<h1>Title</h1><p>Hello <b>world</b></p><ul><li>one</li><li>two</li></ul>"
    app.get("file_uploader")[0].set_value(("page.html", html, "text/html")).run()
    assert not app.exception
    app.button[0].click().run()
    assert not app.exception, app.exception
    assert not app.error, [e.value for e in app.error]
    markdown = app.text_area[0].value
    assert "# Title" in markdown and "**world**" in markdown and "one" in markdown
