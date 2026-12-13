"""Live Wikidata / Wikipedia / Wiktionary tests; skipped when there is no network."""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel
import socket

import pytest

K = "ai_platform.backend.service_layer.ai_algorithms.knowledge.wikimedia"


def _need_network():
    try:
        socket.create_connection(("www.wikidata.org", 443), timeout=3).close()
    except OSError:
        pytest.skip("no network access to Wikimedia")


def test_wikidata_warsaw():
    _need_network()
    from importlib import import_module
    wm = import_module(K)
    rows = wm.wikidata_query('SELECT ?l WHERE { wd:Q270 rdfs:label ?l . FILTER(lang(?l)="pl") }')
    assert rows and rows[0]["l"] == "Warszawa"


def test_wikipedia_pl_and_en():
    _need_network()
    from importlib import import_module
    wm = import_module(K)
    pl = wm.wikipedia_page("Warszawa", "pl")
    en = wm.wikipedia_page("Warsaw", "en")
    assert pl and "stolica" in pl.text.lower() and pl.links
    assert en and "capital" in en.text.lower()


def test_wiktionary_entry():
    _need_network()
    from importlib import import_module
    wm = import_module(K)
    entry = wm.wiktionary_entry("kot", "en")
    assert entry and "kot" in entry.text.lower()
