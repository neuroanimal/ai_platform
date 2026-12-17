# 56_demo_page_review

Status: done. Start 01:17, end about 01:30 (2026-12-17). No packages installed, nothing downloaded.
Pages repo `/home/estagrz/repo/github/neuroanimal.github.io` (commit 63bccd1, not pushed): **no fixes were needed, no commit made there**.

## Checked
- Privacy: Tesseract OCR (pytesseract) of all 8 PNGs in `ai_platform/assets/`, searched for estagrz, E-5CG, /home/, ericsson, e-mail addresses, sk-/AIza/hf_ keys. Only hit: `jan.kowalski@example.com` in `st_pii.png`, the fake address from the README example. Accepted. Caveat: OCR on small text can miss things; nothing sensitive is visible in the OCR text of any image.
- Links: all 47 internal anchors resolve to an id on the page; 0 missing. All 8 `src` files exist. External: github.com/neuroanimal/ai_platform 200, neuroanimal.github.io 200 (HEAD).
- Snippets: all 72 python/text blocks on the page equal README blocks verbatim; the 3 other blocks are the bash blocks (CLI, REST, Streamlit), not compared by script. Re-ran 5 scenarios (linguistic, knowledge_graph, rules, timeseries, htr): output identical to the page.
- Accessibility (axe-core not available offline): all 8 images have descriptive alt text; one h1, then h2 and h3 with no skipped level; lang=en, viewport meta, main/nav/header/footer once each, no duplicate ids, no unnamed links. Contrast (WCAG formula): dark theme 8.2 to 15.6, light theme 5.9 to 15.2, all above 4.5. Keyboard: Tab order is skip link, header links, then the table of contents in document order; focus outline solid 3px on every stop. No horizontal scroll at 1280 or 390 px.
- Portfolio: ran `tools/portfolio/build_index.py`; `git status` stayed clean, so `index.html` is exactly what the generator produces. ai_platform row shows "Live demo" linking to https://neuroanimal.github.io/ai_platform/ (commit changed the generator's data row, not the HTML by hand).
- Screenshots (full page): `scripts/night_run/results/56_screens/ai_platform_1280.png` and `ai_platform_390.png`.

## Not done / follow-ups
- Not checked in a screen reader; axe-core would add automated rules if it is ever installed.
- Page not pushed; Greg pushes after review.
