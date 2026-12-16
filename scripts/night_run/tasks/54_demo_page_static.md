Static demo page for ai_platform on GitHub Pages (Greg, 2026-12-17: static page with screenshots
first, interactive versions later). This task works in TWO repositories:
`/home/estagrz/repo/github/ai_platform` (source of the scenarios) and
`/home/estagrz/repo/github/neuroanimal.github.io` (the Pages site, branch: check `git branch`).
Commit in both; push in neither.

- Read first: the Pages repo `README.md`, `index.html`, `tools/portfolio/build_index.py` and
  `index.template.html` (the portfolio index is GENERATED - never edit index.html by hand; add the
  demo URL to the ai_platform row in build_index.py and regenerate), and one existing demo
  subpage (e.g. `ocr_in_browser/` or the bip_krk demo) to match its style, layout and fonts.
- Create `ai_platform/` in the Pages repo: `index.html` (one static page, no build step, no
  external CDN), `assets/` with screenshots. Content: what ai_platform is (2-3 sentences), then one
  card per area from the README scenarios of night task 53 - the code snippet and its REAL output
  (copy from running it, not invented), plus a screenshot where there is a UI.
- Screenshots with Playwright Chromium (installed): the Streamlit app (start it on 127.0.0.1 in a
  subprocess with a timeout, capture each page, stop it), the REST API's /docs page, two or three
  existing HTML reports (zero-shot benchmark, tool-calling table, VERIFIED.html), charts
  produced by the visualization adapters. PNG, max width 1200 px, optimise (Pillow, quality/size) so
  the whole `assets/` stays under 5 MB. No personal data, keys, hostnames or paths of this machine in
  any screenshot or text (redact `/home/estagrz`, `E-5CG...`).
- Accessibility: alt text on every image, headings in order, sufficient contrast, keyboard-usable
  navigation (a table of contents with anchors).
- Link the page from the portfolio row ("Live demo"), from ai_platform's README, and back to the repo.
- Verify: open the page locally with Playwright, check there are no broken links or missing images,
  take a full-page screenshot into the result file's folder.
