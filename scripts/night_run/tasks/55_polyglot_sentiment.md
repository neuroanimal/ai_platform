Polyglot pl/en (Greg approved points 1 and 3, 2026-12-17).
- Source found: Hugging Face dataset `dcipheranalytics/polyglot3` (index.json lists 196 files; for pl and en
  it has ONLY `sentiment2/pl/pl.sent.pkl.tar.bz2` 20962 B and `sentiment2/en/en.sent.pkl.tar.bz2` 23728 B).
  Download URL pattern: `https://huggingface.co/datasets/dcipheranalytics/polyglot3/resolve/main/<path>`.
- SECURITY: these are pickles from a small private repository. Before loading, check the md5 against index.json
  and inspect each pickle with `pickletools.dis` / `pickletools.genops` WITHOUT unpickling: allow only
  opcodes and GLOBALs that build plain data (dict, list, str, int, float, and numpy/collections reconstructors
  if present); refuse anything referencing os, subprocess, builtins.eval/exec, etc. Record what was found.
  Only if clean, unpack into `~/polyglot_data/sentiment2/<lang>/` in polyglot's layout.
- In `.venv.ai39`: add sentiment (word polarity and text polarity) to `text/polyglot_nlp.py`, test pl and en;
  tests skip without the files. Document the source and the check in the module docstring.
- TODO.md: "Polyglot pl/en NER, morphology, transliteration, POS: no model source exists (checked 2026-12-17:
  Stony Brook 403, GCS bucket 403 billing, Wayback empty, polyglot3 HF mirror has 25 other languages);
  use spaCy / Morfeusz 2 / Stanza instead." Embeddings mirror `Word2vec/polyglot_words_embeddings_pol` (65 MB)
  noted as optional, NOT downloaded.