"""Click through every page of the Streamlit app in a real Chromium and screenshot each.

    python scripts/streamlit_browser_tour.py OUT_DIR [--port 8765] [--headed]

Starts the app on 127.0.0.1 in a subprocess (its own PID, stopped at the end), uses sample
inputs on every page, writes ``NN_<page>.png`` and ``report.json`` (errors seen per page).
"""
# pylint: disable=import-outside-toplevel,too-many-positional-arguments,consider-using-with
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
APP = os.path.join(ROOT, "code", "backend", "ui_layer", "web", "streamlit_app",
                   "ai_algorithms_app.py")
PAGES = ("OCR", "Translation", "Zero-shot", "Keywords", "Linguistic analysis", "PII",
         "Documents", "Charts")


def _sample_png(path: str) -> None:
    """Write a PNG with printed text for the OCR page."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (500, 90), "white")
    ImageDraw.Draw(img).text((10, 20), "Hello world 2026", fill="black",
                             font=ImageFont.load_default(size=40))
    img.save(path)


def _wait_health(port: int, seconds: int = 60) -> bool:
    """True when /_stcore/health answers ok within ``seconds``."""
    end = time.time() + seconds
    while time.time() < end:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=2) as r:
                if r.read().strip() == b"ok":
                    return True
        except OSError:
            time.sleep(1)
    return False


# What proves that a page produced its result (a CSS selector that only exists after the run).
MARKERS = {
    "OCR": 'textarea[aria-label="Text"]',
    "Translation": '[data-testid="stMain"] [data-testid="stAlert"]',
    "Zero-shot": '[data-testid="stMain"] [data-testid="stAlert"]',
    "Keywords": '[data-testid="stTable"]',
    "Linguistic analysis": '[data-testid="stDataFrame"]',
    "PII": '[data-testid="stTable"]',
    "Documents": 'textarea[aria-label="Markdown"]',
    "Charts": '[data-testid="stImage"], iframe',
}
BUTTONS = {"Documents": "Convert", "Charts": "Draw"}


def _step(page, name: str, report: dict, out: str, index: int, wait_ms: int = 120000) -> None:
    """Press the page button, wait for the page's result marker, record errors, screenshot."""
    errors = []
    try:
        button = page.get_by_role("button", name=BUTTONS.get(name, "Run"), exact=True)
        button.first.wait_for(state="visible", timeout=30000)
        button.first.click()
        page.wait_for_selector(MARKERS[name], state="visible", timeout=wait_ms)
        page.wait_for_selector("text=Working...", state="detached", timeout=wait_ms)
        # the script is finished when Streamlit's running indicator (the "Stop" button) is gone
        page.wait_for_selector('[data-testid="stStatusWidget"]', state="detached", timeout=wait_ms)
        page.wait_for_timeout(1000)
        errors = [e.inner_text() for e in page.locator('[data-testid="stException"]').all()]
        # an st.error box has the alert role with an error icon; its text starts with a class name
        errors += [e.inner_text() for e in page.locator(
            '[data-testid="stMain"] [data-testid="stAlert"]').all()
                   if "Error:" in e.inner_text() or "Exception" in e.inner_text()]
    except Exception as exc:  # pylint: disable=broad-exception-caught
        errors.append(f"tour: {type(exc).__name__}: {str(exc)[:200]}")
    page.screenshot(path=os.path.join(out, f"{index:02d}_{name.replace(' ', '_')}.png"),
                    full_page=True)
    report[name] = errors


def main() -> int:
    """Run the tour; exit 1 when a page showed an error."""
    parser = argparse.ArgumentParser()
    parser.add_argument("out")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--headed", action="store_true")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    from playwright.sync_api import sync_playwright

    workdir = tempfile.mkdtemp()
    png = os.path.join(workdir, "hello.png")
    html = os.path.join(workdir, "page.html")
    _sample_png(png)
    with open(html, "w", encoding="utf-8") as handle:
        handle.write("<h1>Title</h1><p>Hello <b>world</b></p><ul><li>one</li></ul>")
    server = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", APP, "--server.address", "127.0.0.1",
         "--server.port", str(args.port), "--server.headless", "true",
         "--browser.gatherUsageStats", "false"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    report: dict = {}
    try:
        if not _wait_health(args.port):
            print("app did not start")
            return 2
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=not args.headed)
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            page.goto(f"http://127.0.0.1:{args.port}")
            page.wait_for_selector('[data-testid="stSidebar"]', timeout=60000)
            for index, name in enumerate(PAGES, 1):
                page.locator('[data-testid="stSidebar"]').get_by_text(name, exact=True).click()
                page.wait_for_selector(f'h2:has-text("{name}")', timeout=30000)
                if name == "OCR":
                    page.locator('input[type="file"]').set_input_files(png)
                    page.wait_for_selector("text=hello.png", timeout=30000)
                if name == "Documents":
                    page.locator('input[type="file"]').set_input_files(html)
                    page.wait_for_selector("text=page.html", timeout=30000)
                _step(page, name, report, args.out, index)
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=15)
        except subprocess.TimeoutExpired:
            server.kill()
    with open(os.path.join(args.out, "report.json"), "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 1 if any(report.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
