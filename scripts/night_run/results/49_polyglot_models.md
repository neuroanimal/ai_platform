# 49_polyglot_models

Status: partial (blocked by the server, not by code)
Start 2026-12-14 21:11, end about 21:25.

Done:
- Google source works for the INDEX: `Downloader(server_index_url="polyglot-models", source="google")`
  lists 938 packages (the URL must be the bucket name; the default https URL gives a JSON error).
- Sizes (GCS `size`): ner2 pl 268 kB, en 264 kB; morph2 pl 121 kB, en 109 kB; transliteration2 pl 213 kB
  (no en); sentiment2 pl 21 kB, en 24 kB; pos2 en 170 kB (no pl); embeddings2 pl 59 MB, en 25 MB.
- DOWNLOAD fails for every object: HTTP 403, body "The billing account for the owning project is
  disabled in state absent" (also via storage.googleapis.com and `alt=media`). The Wayback Machine has
  no copy. Nothing was downloaded; empty dirs the downloader created in `~/polyglot_data` were removed.
- Added `download_models()` and the google-source note to `text/polyglot_nlp.py`; added tests for NER,
  morphology and transliteration (pl, en) in `test_py39_venv_live.py` that skip while models are absent
  (1 passed, 3 skipped in `.venv.ai39`).
- Not done: sentiment and POS have no methods in `PolyglotNLP` and no models to test with, so they
  were not added. NER, morphology, transliteration, sentiment, POS remain UNVERIFIED.

Packages installed: none. Data downloaded: none (only listings).
Follow-ups: retry when the bucket is billable again (call `download_models([...])`); or find a mirror
and use `source="mirror"`; consider removing Polyglot models from the plan.
