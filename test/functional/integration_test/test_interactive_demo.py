"""Playwright (headless Chromium) test of the Pyodide demo page (scripts/build_interactive_demo.py).

The page loads Pyodide from the jsDelivr CDN (about 42 MB for all demos), so the test skips when
Playwright, Chromium or the CDN is missing. Downloaded CDN files are kept in
``/tmp/aip_pyodide_cache`` so a repeated run does not download them again (the network is metered).
"""
# pylint: disable=import-outside-toplevel,redefined-outer-name,line-too-long
import hashlib
import importlib.util
import socket
import sys
import threading
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
CACHE = Path("/tmp/aip_pyodide_cache")
CDN = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js"
FIRST_LOAD_MS = 600_000

pytestmark = pytest.mark.skipif(importlib.util.find_spec("playwright") is None, reason="playwright not installed")


def _cdn_reachable() -> bool:
    """True when the Pyodide CDN answers a HEAD request."""
    try:
        with urllib.request.urlopen(urllib.request.Request(CDN, method="HEAD"), timeout=15):
            return True
    except OSError:
        return False


class _Quiet(SimpleHTTPRequestHandler):
    """Static file handler without access-log noise."""

    def log_message(self, *args):  # pylint: disable=arguments-differ
        """Silence the request log."""


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    """Build the page into a temporary folder and serve it on a free local port."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_interactive_demo
    out = tmp_path_factory.mktemp("interactive")
    build_interactive_demo.main(out)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = ThreadingHTTPServer(("127.0.0.1", port), partial(_Quiet, directory=str(out)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{port}/index.html"
    server.shutdown()


def _cached(route):
    """Serve CDN GET requests from the disk cache, filling it on a miss."""
    url = route.request.url
    path = CACHE / hashlib.sha1(url.encode()).hexdigest()
    if path.exists():
        kind = {".wasm": "application/wasm", ".js": "application/javascript", ".json": "application/json"}
        route.fulfill(status=200, body=path.read_bytes(), headers={
            "access-control-allow-origin": "*",
            "content-type": next((v for k, v in kind.items() if url.endswith(k)), "application/octet-stream")})
        return
    response = route.fetch()
    if response.status == 200:
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(response.body())
    route.fulfill(response=response)


def _open(pw, site):
    """Open the page in headless Chromium with the CDN cache; skip when Chromium is missing."""
    try:
        browser = pw.chromium.launch(headless=True)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        pytest.skip(f"Chromium not available: {exc}")
    page = browser.new_page()
    page.route("**/cdn.jsdelivr.net/**", _cached)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site)
    return browser, page, errors


def _run(page, name):
    """Press Run of one demo, wait for its output and return the text."""
    page.click(f'form[data-demo="{name}"] button')
    page.wait_for_function(
        "n => { const t = document.getElementById('out-' + n).textContent;"
        " return t !== 'Press Run.' && t !== 'Working ...'; }", arg=name, timeout=FIRST_LOAD_MS)
    text = page.inner_text(f"#out-{name}")
    assert not text.startswith("Error"), f"{name}: {text}"
    return text


def test_plot_demos_and_q_learning(site):
    """k-means, PCA, classifiers, Isolation Forest and Q-learning: output text, SVG plot and its accessible name."""
    if not _cdn_reachable():
        pytest.skip("Pyodide CDN not reachable")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser, page, errors = _open(pw, site)
        expectations = {
            "kmeans": ["clusters asked for: 3", "silhouette score", "cluster 3:"],
            "pca": ["PCA explained variance", "->  equal", "first principal axis"],
            "clf": ["SVM, RBF kernel", "accuracy on held-out points"],
            "iso": ["flagged as anomalies", "planted outliers found"],
            "ql": ["greedy policy over 100 test episodes", "learned action per square"],
        }
        for name, needles in expectations.items():
            text = _run(page, name)
            for needle in needles:
                assert needle in text, f"{name}: {needle!r} missing from:\n{text}"
            svg = f"#plot-{name} svg"
            assert page.get_attribute(svg, "role") == "img"
            assert page.text_content(f"#plot-{name} svg title") and page.text_content(f"#plot-{name} svg desc")
            assert page.locator(f"{svg} circle, {svg} rect, {svg} path").count() > 10
        # k-means finds the three blobs: three non-empty clusters of about 50 points
        assert "cluster 1: 5" in page.inner_text("#out-kmeans") or "cluster 1: 4" in page.inner_text("#out-kmeans")
        # deterministic ice, 1500 episodes: the learned greedy policy reaches the goal
        assert "reaches the goal in 100%" in page.inner_text("#out-ql")
        # other classifiers and the slippery variant run too
        for model in ("knn", "nb"):
            page.select_option("#clf-model", model)
            assert "accuracy on held-out points" in _run_again(page, "clf")
        page.select_option("#ql-slip", "1")
        assert "slippery" in _run_again(page, "ql")
        assert not errors, errors
        browser.close()


def _run_again(page, name):
    """Run a demo a second time: wait until the previous output was replaced by a fresh one."""
    page.evaluate("n => { document.getElementById('out-' + n).textContent = 'Working ...'; }", name)
    return _run(page, name)


def test_every_demo_runs(site):
    """Load the page once and run all six demos; each must print its expected output."""
    if not _cdn_reachable():
        pytest.skip("Pyodide CDN not reachable")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(headless=True)
        except Exception as exc:  # pylint: disable=broad-exception-caught
            pytest.skip(f"Chromium not available: {exc}")
        page = browser.new_page()
        page.route("**/cdn.jsdelivr.net/**", _cached)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(site)
        assert "Nothing loaded yet" in page.inner_text("#status")
        expectations = {
            "kb": ["anna", "grandparentOf", "rule1"],
            "knap": ["greedy (by value density): value 160", "dynamic programming:       value 220", "greedy loses 60"],
            "lcs": ["longest common subsequence: 'BCBA'"],
            "ga": ["best fitness", "evaluations"],
            "text": ["tokens of the first document: bank", "most frequent 2-grams", "document 3"],
            "rvm": ["relevance vectors kept", "RMSE against the true sin(x)"],
        }
        for name, needles in expectations.items():
            page.click(f'form[data-demo="{name}"] button')
            page.wait_for_function(
                "n => { const t = document.getElementById('out-' + n).textContent;"
                " return t !== 'Press Run.' && t !== 'Working ...'; }", arg=name, timeout=FIRST_LOAD_MS)
            text = page.inner_text(f"#out-{name}")
            assert not text.startswith("Error"), f"{name}: {text}"
            for needle in needles:
                assert needle in text, f"{name}: {needle!r} missing from:\n{text}"
        # an invalid input is reported in the output region instead of breaking the page
        page.fill("#knap-weights", "10, 20")
        page.click('form[data-demo="knap"] button')
        page.wait_for_function("document.getElementById('out-knap').textContent.startsWith('Error')", timeout=60_000)
        assert "same length" in page.inner_text("#out-knap")
        # keyboard: submit by Enter inside a field
        page.fill("#lcs-a", "AGGTAB")
        page.fill("#lcs-b", "GXTXAYB")
        page.press("#lcs-b", "Enter")
        page.wait_for_function("document.getElementById('out-lcs').textContent.includes('GTAB')", timeout=60_000)
        assert page.get_attribute("#status", "aria-live") == "polite"
        assert not errors, errors
        browser.close()
