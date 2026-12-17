# 55_polyglot_sentiment

- Status: done
- Start 2026-12-17 01:15, end about 01:30
- Done: downloaded `sentiment2/pl|en/*.sent.pkl.tar.bz2` (20962 B, 23728 B; plus index.json 22 kB) from the HF dataset
  `dcipheranalytics/polyglot3`. md5 of both matched index.json. Pickle inspection with `pickletools.genops`, no unpickling:
  only data opcodes (APPENDS, BININT*, BINSTRING, BINUNICODE, BUILD, EMPTY_LIST, NEWFALSE, NONE, REDUCE, TUPLE*...) and GLOBALs
  `numpy.core.multiarray _reconstruct`, `numpy ndarray`, `numpy dtype`; no os / subprocess / builtins, no STACK_GLOBAL. Clean.
- Installed to `~/polyglot_data/sentiment2/<lang>/<lang>.sent.pkl.tar.bz2`. Decision: the archive is kept packed, because
  polyglot opens an unpacked .pkl as text and fails (UnicodeDecodeError); it only reads .bz2/.gz via tarfile.
- `text/polyglot_nlp.py`: added `word_polarity`, `polarity` (0.0 when no word is scored; polyglot's own divides by zero) and
  `pickle_globals` (static check helper). Docstring records source and check. Verified: dobry +1, okropny -1, good +1, terrible -1.
- Tests (`test_py39_venv_live.py`, run in .venv.ai39): sentiment pl/en and pickle_globals detect os.system: 4 passed, 3 skipped (the
  old NER/morph/translit skips). Pylint 10.00/10.
- TODO.md: note added under "Next" (no model source for pl/en NER, morphology, transliteration, POS; use spaCy / Morfeusz 2 / Stanza).
- Skipped: embeddings mirror (65 MB), as instructed. No packages installed, nothing in the Back-End venv touched.
- Commits: 6f19730 b05e2e0 
- Follow-up: the mirror is unofficial; the md5 only proves consistency with its own index.
