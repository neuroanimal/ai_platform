"""Web text extraction (trafilatura) on a saved HTML string, no network."""
# pylint: disable=missing-function-docstring
import pytest

pytest.importorskip("trafilatura")

# pylint: disable=wrong-import-position
from ai_platform.backend.service_layer.ai_algorithms.text.web import extract_text, fetch_text

HTML = """<html><head><title>Raport roczny</title>
<meta property="article:published_time" content="2026-03-14"></head>
<body><nav>Menu Home Contact</nav>
<article><h1>Raport roczny</h1>
<p>Spółka zakończyła rok z wynikiem dodatnim, a przychody wzrosły o dwanaście procent
w porównaniu z rokiem poprzednim, głównie dzięki nowym kontraktom.</p>
<p>Zarząd planuje dalsze inwestycje w badania i rozwój oraz rozszerzenie zespołu inżynierów
w kolejnych kwartałach.</p></article>
<footer>Copyright 2026 stopka</footer></body></html>"""


def test_extract_text_title_date_and_boilerplate_removed():
    page = extract_text(HTML, url="https://example.org/r")
    assert "przychody wzrosły" in page.text
    assert "Menu Home" not in page.text
    assert page.title == "Raport roczny"
    assert page.date == "2026-03-14"
    assert page.url == "https://example.org/r"


def test_empty_html_gives_empty_text():
    assert extract_text("<html></html>").text == ""


def test_fetch_text_rejects_non_http_and_wraps_errors(monkeypatch):
    with pytest.raises(ValueError):
        fetch_text("file:///etc/passwd")
    with pytest.raises(ValueError):          # loopback is refused (SSRF guard) ...
        fetch_text("http://127.0.0.1:9/", timeout=1)
    monkeypatch.setenv("AIP_ALLOW_PRIVATE_URLS", "1")   # ... unless explicitly allowed
    with pytest.raises(RuntimeError):
        fetch_text("http://127.0.0.1:9/", timeout=1)
