"""
Wikimedia helpers: Wikidata SPARQL, Wikipedia and Wiktionary text (plain HTTP).

Every request carries a descriptive ``User-Agent`` (Wikimedia rejects anonymous
clients) and a timeout. Network errors raise ``WikimediaError``.

- ``wikidata_query(sparql)``: rows of the Wikidata Query Service as dicts of values;
- ``wikipedia_page(title, lang)``: plain text, URL and linked page titles;
- ``wiktionary_entry(word, lang)``: plain text of the entry (``lang`` is the
  Wiktionary edition, e.g. ``en`` or ``pl``);
- ``wikidata_search(text, lang)``: entities matching a label (``wbsearchentities``).

Politeness: requests to one host are spaced at least ``MIN_INTERVAL`` seconds
apart, and HTTP 429 / 5xx and connection errors are retried ``RETRIES`` times
with exponential backoff (a ``Retry-After`` header is honoured, capped at
``MAX_BACKOFF``). Client errors such as 404 are not retried.
"""
import threading
import time
from urllib.parse import urlparse
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ai_platform.common.util.safe_input import check_public_url

from .._optional import require

USER_AGENT = "ai-platform/0.1 (https://github.com/; ai_platform knowledge tools) python-requests"
WIKIDATA_ENDPOINT = "https://query.wikidata.org/sparql"
DEFAULT_TIMEOUT = 20.0
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
MIN_INTERVAL = 0.5   # seconds between two requests to the same host
RETRIES = 3          # extra attempts after the first one
BACKOFF = 1.0        # first wait; doubles each retry
MAX_BACKOFF = 30.0
RETRY_STATUS = (429, 500, 502, 503, 504)

_last_request: Dict[str, float] = {}
_lock = threading.Lock()


def _throttle(host: str, interval: float) -> None:
    """Sleep until ``interval`` seconds have passed since the last request to ``host``."""
    with _lock:
        wait = _last_request.get(host, 0.0) + interval - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last_request[host] = time.monotonic()


def _retry_wait(response: Any, attempt: int) -> float:
    """Seconds to wait before the next try: ``Retry-After`` or exponential backoff."""
    header = getattr(response, "headers", {}).get("Retry-After", "") if response is not None else ""
    delay = float(header) if str(header).isdigit() else BACKOFF * 2 ** attempt
    return min(delay, MAX_BACKOFF)


class WikimediaError(RuntimeError):
    """Network or API failure when talking to a Wikimedia service."""


@dataclass
class WikiPage:
    """A Wikipedia or Wiktionary page."""
    title: str
    lang: str
    url: str
    text: str
    links: List[str] = field(default_factory=list)


def _get(url: str, params: Dict[str, Any], timeout: float, user_agent: str) -> Dict[str, Any]:
    """GET returning parsed JSON; maps failures to WikimediaError.

    Spaces requests per host and retries transient failures (see module docstring).
    """
    requests = require("requests")
    check_public_url(url)          # http(s) only, no private/loopback target (SSRF)
    host = urlparse(url).netloc
    for attempt in range(RETRIES + 1):
        _throttle(host, MIN_INTERVAL)
        response = None
        try:
            response = requests.get(url, params=params, timeout=timeout,
                                    headers={"User-Agent": user_agent,
                                             "Accept": "application/json"})
            if response.status_code in RETRY_STATUS and attempt < RETRIES:
                time.sleep(_retry_wait(response, attempt))
                continue
            response.raise_for_status()
            return response.json()
        except (requests.ConnectionError, requests.Timeout) as exc:
            if attempt < RETRIES:
                time.sleep(_retry_wait(None, attempt))
                continue
            raise WikimediaError(f"{url}: {exc}") from exc
        except (requests.RequestException, ValueError) as exc:
            raise WikimediaError(f"{url}: {exc}") from exc
    raise WikimediaError(f"{url}: no response")  # pragma: no cover


def wikidata_query(sparql: str, timeout: float = DEFAULT_TIMEOUT,
                   endpoint: str = WIKIDATA_ENDPOINT,
                   user_agent: str = USER_AGENT) -> List[Dict[str, str]]:
    """Run a SPARQL query on Wikidata; one dict (variable -> value) per row."""
    data = _get(endpoint, {"query": sparql, "format": "json"}, timeout, user_agent)
    return [{key: cell.get("value", "") for key, cell in row.items()}
            for row in data.get("results", {}).get("bindings", [])]


# pylint: disable-next=too-many-positional-arguments
def _mediawiki_page(site: str, lang: str, title: str, timeout: float,
                    user_agent: str, with_links: bool) -> Optional[WikiPage]:
    """Fetch plain-text extract (and links) of a page through the MediaWiki API."""
    api = f"https://{lang}.{site}.org/w/api.php"
    props = "extracts|info" + ("|links" if with_links else "")
    params = {"action": "query", "format": "json", "prop": props, "titles": title,
              "explaintext": 1, "redirects": 1, "inprop": "url", "pllimit": "max"}
    data = _get(api, params, timeout, user_agent)
    pages = data.get("query", {}).get("pages", {})
    page = next(iter(pages.values()), None)
    if not page or "missing" in page:
        return None
    links = [link["title"] for link in page.get("links", [])]
    return WikiPage(page.get("title", title), lang, page.get("fullurl", ""),
                    page.get("extract", ""), links)


def wikipedia_page(title: str, lang: str = "en", timeout: float = DEFAULT_TIMEOUT,
                   user_agent: str = USER_AGENT, with_links: bool = True) -> Optional[WikiPage]:
    """Plain text and linked titles of a Wikipedia page; ``None`` when it does not exist."""
    return _mediawiki_page("wikipedia", lang, title, timeout, user_agent, with_links)


def wiktionary_entry(word: str, lang: str = "en", timeout: float = DEFAULT_TIMEOUT,
                     user_agent: str = USER_AGENT) -> Optional[WikiPage]:
    """Plain text of a Wiktionary entry; ``None`` when it does not exist."""
    return _mediawiki_page("wiktionary", lang, word, timeout, user_agent, False)


@dataclass
class WikidataEntity:
    """A Wikidata search hit."""
    id: str
    label: str
    description: str
    url: str


def wikidata_search(text: str, lang: str = "en", *, limit: int = 7, entity_type: str = "item",
                    timeout: float = DEFAULT_TIMEOUT, user_agent: str = USER_AGENT,
                    endpoint: str = WIKIDATA_API) -> List[WikidataEntity]:
    """Entities whose label or alias matches ``text`` (Wikidata ``wbsearchentities``).

    ``entity_type`` is ``item`` (Q...), ``property`` (P...) or ``lexeme``; the result
    is in the API's relevance order, empty when nothing matches.
    """
    data = _get(endpoint, {"action": "wbsearchentities", "search": text, "language": lang,
                           "uselang": lang, "type": entity_type, "limit": limit,
                           "format": "json"}, timeout, user_agent)
    return [WikidataEntity(hit.get("id", ""), hit.get("label", ""), hit.get("description", ""),
                           hit.get("concepturi", ""))
            for hit in data.get("search", [])]
