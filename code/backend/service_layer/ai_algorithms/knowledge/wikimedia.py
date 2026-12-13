"""
Wikimedia helpers: Wikidata SPARQL, Wikipedia and Wiktionary text (plain HTTP).

Every request carries a descriptive ``User-Agent`` (Wikimedia rejects anonymous
clients) and a timeout. Network errors raise ``WikimediaError``.

- ``wikidata_query(sparql)``: rows of the Wikidata Query Service as dicts of values;
- ``wikipedia_page(title, lang)``: plain text, URL and linked page titles;
- ``wiktionary_entry(word, lang)``: plain text of the entry (``lang`` is the
  Wiktionary edition, e.g. ``en`` or ``pl``).
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .._optional import require

USER_AGENT = "ai-platform/0.1 (https://github.com/; ai_platform knowledge tools) python-requests"
WIKIDATA_ENDPOINT = "https://query.wikidata.org/sparql"
DEFAULT_TIMEOUT = 20.0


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
    """GET returning parsed JSON; maps failures to WikimediaError."""
    requests = require("requests")
    try:
        response = requests.get(url, params=params, timeout=timeout,
                                headers={"User-Agent": user_agent,
                                         "Accept": "application/json"})
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        raise WikimediaError(f"{url}: {exc}") from exc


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
