"""fetch_text against a stable public page; skips without network or trafilatura."""
# pylint: disable=missing-function-docstring
import socket

import pytest

pytest.importorskip("trafilatura")

# pylint: disable=wrong-import-position
from ai_platform.backend.service_layer.ai_algorithms.text.web import fetch_text

URL = "https://en.wikipedia.org/wiki/Python_(programming_language)"


def test_fetch_text_real_page():
    try:
        socket.create_connection(("en.wikipedia.org", 443), timeout=5).close()
    except OSError:
        pytest.skip("no network")
    try:
        page = fetch_text(URL, timeout=20)
    except RuntimeError as exc:
        pytest.skip(f"page not reachable: {exc}")
    assert "programming language" in page.text.lower()
    assert page.title and "Python" in page.title
