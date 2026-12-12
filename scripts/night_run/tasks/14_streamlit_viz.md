G14: GUI and charts.
- Install `streamlit`, `altair`, `bokeh`, `plotnine`, `pyecharts`, `folium`, `great_tables`
  (dry-run each). Verify the existing adapters in `code/common/visualization/` live
  (render one chart each to a file under /tmp) and fix mismatches.
- `code/frontend/channel/web/streamlit/ai_algorithms_app.py`: a Streamlit app with pages
  for OCR (upload image), translation, zero-shot, keywords, linguistic analysis, and a
  chart page; reuse task 02's CLI functions if present. Test with `streamlit.testing`
  (AppTest) offline. Document `streamlit run ...` in README. Local only - say so (no auth).
