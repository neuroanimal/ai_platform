# 14_streamlit_viz

Status: partial. Start 11:25, end about 11:45 (2026-12-13).

## Done
- Installed streamlit 1.68.0, altair 6.4.0, bokeh 3.10.2, plotnine 0.15.9, pyecharts 2.1.0, folium 1.0.0, great_tables 1.3.0, plus vl-convert-python 1.9.0 (so Altair writes png/svg). Each was dry-run first; no conflicts. Back-End venv check after installs: nothing changed.
- Live check of every existing adapter (altair, bokeh, matplotlib, plotly, seaborn, vegalite, chartjs, d3, ggplot2) x (line, bar, scatter, hist) x (html, png, svg), files under /tmp/viz14. All formats each adapter declares work, except: Plotly png/svg needs kaleido (not installed, needs Chrome), ggplot2 needs Rscript (not installed). No code mismatch found; only two docstrings said "not verified" (altair, bokeh) and were updated.
- App: code/backend/ui_layer/web/streamlit_app/ai_algorithms_app.py, pages OCR (upload), Translation, Zero-shot, Keywords, Linguistic analysis, Charts (altair, matplotlib, seaborn png; plotly, bokeh html; download button). Uses service_layer operations (task 02). Errors shown on the page. Sidebar warns: local only, no authentication. README section added.
- Tests: test_streamlit_app.py, 10 tests (AppTest offline with faked operations, error handling, real chart rendering). With the existing visualization and architecture tests: 42 passed, 1 skipped. Pylint 10.00 on app and test.

## Decisions
- The app is NOT under code/frontend as the task said: DEPENDENCY_RULES.md and the architecture test forbid frontend importing backend. Placed under backend/ui_layer/web (like chat_server). Directory named streamlit_app, not streamlit, to avoid shadowing the package.

## Skipped
- Adapters for plotnine, pyecharts, folium, great_tables (installed only; TODO 0f).
- OCR page not exercised by AppTest (file_uploader unsupported) nor with a real image.

## Commit
f50b03b (feat). Not pushed.
