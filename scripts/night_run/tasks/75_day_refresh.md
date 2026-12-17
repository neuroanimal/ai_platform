End of this run: run the tests touched by 69-74 (`-n 8`), `make test-all-venvs`, regenerate VERIFIED and the demo
page if README scenarios changed (scripts/build_demo_page.py), tidy TODO.md, and write
`scripts/night_run/results/DAY_2026-12-17.md` (what is new, what to push where). Also check that no
`h2o.jar` JVM, Ray, Streamlit, uvicorn or Docker `aip-*` process is left running; stop only what this run started.