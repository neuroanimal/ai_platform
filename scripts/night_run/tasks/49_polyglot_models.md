Polyglot models: the Stony Brook server returns 403, but the OFFICIAL Google Cloud Storage bucket
`polyglot-models` is reachable through the GCS JSON API (checked 2026-12-14):
`https://www.googleapis.com/storage/v1/b/polyglot-models/o?prefix=ner2/pl` lists
`ner2/pl/pl_ner.pkl.tar.bz2` with a `mediaLink`. Polyglot's downloader supports it natively:
`Downloader.DEFAULT_SOURCE = 'google'` with bucket `polyglot-models` (read
`polyglot/downloader.py` around line 350 in `.venv.ai39`).
- In `.venv.ai39`: configure the downloader for the google source (or download the objects by
  their mediaLink into `~/polyglot_data/` in the layout polyglot expects). List object sizes first
  (`size` field); fetch only pl and en: embeddings2, ner2, morph2, transliteration2, sentiment2,
  pos2 where present. Record sizes (expected a few MB to ~100 MB in total).
- Verify `text/polyglot_nlp.py` NER, morphology, transliteration, sentiment, POS for pl and en;
  tests skip when the models are absent. Document the google-source setting in the module docstring.