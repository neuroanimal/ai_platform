# 64_demo_local_mode

Status: done. Start 2026-12-17 03:00, end about 03:12.

Done:
- `scripts/demo_local.sh`: starts the REST API (8800) and Streamlit (8501) on 127.0.0.1, writes demo
  inputs, waits for both, prints URLs, stops both on Ctrl+C (trap kills only its own PIDs).
- `scripts/demo_local_samples.py`: writes ocr_sample.png, sample_pl/en/pii.txt, sample.html to /tmp/aip_demo_local.
- Page `ai_platform/local/index.html` in the Pages repo (committed there, not pushed).

Test (really run): started the script, `/docs` 200, Streamlit `/_stcore/health` ok, `/ocr` on the sample
returned "Hello OCR 2026", `/pii`, `/keywords`, `/methods` answered, Streamlit page 200; after SIGINT both
ports were closed. Not tested: clicking the Streamlit pages (same as before), translation/zero-shot calls.

Skipped: pylint not installed in .venv.ai313, so the new Python file was not linted (docstrings are present).
Packages installed: none. Downloads: none.
Follow-ups: the page reuses existing screenshots; a fresh one of the demo run would be better.
