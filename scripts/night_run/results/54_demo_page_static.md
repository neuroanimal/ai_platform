# 54_demo_page_static

- Status: done
- Start 2026-12-17 00:54, end about 01:00 (CET)
- Commits: ai_platform 089e70d (builder + README link); neuroanimal.github.io 63bccd1 (page, assets, portfolio row). Nothing pushed.

## What was done
- `scripts/build_demo_page.py` (pylint 10.00) reads the README section "Example scenarios" and writes
  `neuroanimal.github.io/ai_platform/index.html`: 38 cards (34 scenarios + CLI, REST, MCP, Streamlit), each with its code
  and its real output copied from the README (which came from real runs). No build step, no CDN, no external requests.
- Screenshots (Playwright Chromium, 1200 px, quantised PNG, whole `assets/` = 248 KB): Streamlit start page, Keywords,
  PII and Charts pages (run live on 127.0.0.1), REST `/docs`, and three reports (VERIFIED.html, zero-shot, tool calling).
  Servers were started with timeouts and stopped afterwards. Attached to the Keywords, PII, Charts, REST API and Streamlit cards; reports in a "Reports" section.
- Accessibility: skip link, ordered headings (h1, h2, h3 verified, no jumps), alt text on all 8 images, contents list with anchors
  (no missing anchors, no duplicate ids), focus outlines, light and dark colour schemes with readable contrast.
- Links: portfolio row AI Platform now has the demo URL (index.html regenerated with build_index.py, only that row changed);
  ai_platform README links to the page; page links back to the portfolio and the repo.
- Verified with Playwright on the local file: 8/8 images load, 0 external requests. Full page screenshot:
  `scripts/night_run/results/54_demo_page_static/full_page.png`.

## Skipped / notes
- Reports shown only as screenshots (viewport top), not copied as HTML. Only one Streamlit page was run with a result per page; Documents, OCR etc. not shown.
- Chart image of the visualization adapters: the Streamlit Charts page (Altair) is used; no separate Plotly/Matplotlib images.
- Redaction check: grep of index.html for the user name, host and /home/ found nothing; screenshots show no paths (viewed).
- The demo page is only live after you push the Pages repo. The portfolio link is dead until then.
- Packages installed: none. Back-End venv untouched. No Docker, no downloads, no paid API.

## Follow-ups
- Rerun `python scripts/build_demo_page.py <pages>/ai_platform` whenever the README scenarios change.
- Interactive versions (e.g. in-browser) later.
