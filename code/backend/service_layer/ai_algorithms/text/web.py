"""
Main-text extraction from web pages with trafilatura.

``fetch_text(url)`` downloads a page (timeout, explicit User-Agent) and returns the
main text, title and date. ``extract_text(html)`` does the extraction on an HTML
string, without network, and is what the offline test uses.
"""
# pylint: disable=too-few-public-methods
import json
from dataclasses import dataclass
from typing import Optional

from ai_platform.common.util.safe_input import fetch_bytes, redact

from .._optional import require

USER_AGENT = "ai-platform/1.0 (+text extraction; contact: local)"


@dataclass
class WebText:
    """Extracted page: main text, title, date (ISO string) and source url."""

    text: str
    title: Optional[str] = None
    date: Optional[str] = None
    url: Optional[str] = None


def extract_text(html: str, url: Optional[str] = None) -> WebText:
    """Extract main text, title and date from an HTML string (no network)."""
    trafilatura = require("trafilatura")
    raw = trafilatura.extract(html, output_format="json", with_metadata=True,
                              url=url, include_comments=False)
    if not raw:
        return WebText(text="", url=url)
    data = json.loads(raw)
    return WebText(text=data.get("text") or "", title=data.get("title"),
                   date=data.get("date"), url=url)


def fetch_text(url: str, timeout: float = 15.0) -> WebText:
    """Download ``url`` (``timeout`` seconds, User-Agent set) and extract its text.

    Raises ``ValueError`` for a non-http(s) url or one that points at a private address and ``RuntimeError`` when the page
    cannot be downloaded.
    """
    if not url.lower().startswith(("http://", "https://")):
        raise ValueError("only http and https urls are supported")
    requests = require("requests")
    try:
        # SSRF guard: private/loopback targets refused, redirects re-checked, size limited
        _, body, response = fetch_bytes(url, timeout=timeout,
                                        headers={"User-Agent": USER_AGENT})
    except requests.RequestException as exc:
        raise RuntimeError(f"cannot download {url}: {redact(str(exc))}") from exc
    html = body.decode(response.encoding or "utf-8", errors="replace")
    return extract_text(html, url=url)
