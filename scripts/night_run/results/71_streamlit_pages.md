# 71_streamlit_pages

Status: done. Start 11:06, end about 11:16 (2026-12-17).

## Done
- `test/functional/integration_test/test_streamlit_pages.py` (2 tests, passed, 14 s): AppTest drives the Documents page. It selects the page in the sidebar, injects an HTML upload with `FileUploader.set_value`, clicks Convert and checks the Markdown. The uploader can be driven, so no page refactor was needed (same as OCR in task 42).
- `scripts/streamlit_browser_tour.py` (Pylint 10.00): starts the app on 127.0.0.1:8765 as its own subprocess (terminated at the end), opens real Chromium via Playwright (headless; `--headed` available), uses a sample input on every page (generated PNG for OCR, HTML file for Documents), clicks the run button, waits for a result marker of that page, screenshots, writes `report.json`.
- Screenshots: `scripts/night_run/results/71_screenshots/` (8 PNG, 400 KB, committed because under 1 MB). I looked at all eight: OCR "Hello world 2026", Translation "Good morning, how are you?", Zero-shot "ekonomia" with bar chart, Keywords table, Linguistic analysis tokens/entities, PII findings table, Documents Markdown, Charts Altair line.

## What broke (in my script, not in the app)
The first two tour runs reported "no errors" while screenshots showed "Working..." or no result: the spinner wait returned before the spinner appeared, and the `stAlert` marker also matched the sidebar warning. I did not accept the clean report; fixed with page-specific result markers scoped to `stMain`, and a wait for Streamlit's running indicator to disappear. The app itself needed no fix: no page showed an error.

## Not driven
easyocr/paddleocr/TrOCR engines, pdf/docx uploads, non-default options on each page, other browsers, headed mode.

## Other
No packages installed (Playwright and Chromium were already present), nothing downloaded, no Docker. Commit: faae57d (code, test, TODO.md line 83, screenshots).
