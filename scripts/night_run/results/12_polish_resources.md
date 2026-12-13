# 12_polish_resources

- Status: done
- Start 10:49, end about 10:58 (2026-12-13)
- Commit: abfa83f

## Done
- `text/english_sentiment.py`: TextBlob `sentiment()` (polarity, subjectivity, label with threshold) and `noun_phrases()`. Named `english_sentiment` because a module called `sentiment` would be shadowed by the function of the same name in the package. English only; documented as rule-based.
- `text/corpora.py`: `Corpus` / `Document` (id, text, metadata) and loaders `from_huggingface` (reads CSV/JSON/JSONL/Parquet/`.txt` files of the dataset repo through huggingface_hub, no loading scripts), `from_wikipedia` (reuses `knowledge.wikimedia`), `from_folder` (source and date metadata), `from_sjp` (optional, returns None when the file is absent, reads zip or txt, never downloads). Exported from `text/__init__.py`.
- Polish sets checked on the Hub: `allegro/klej-polemo2-in` and `-out` exist (CSV `sentence,target`, ~5 MB train), `clarin-pl/polemo2-official` exists (`data/*.txt` with `__label__` prefix; reader implemented, not run live). Live test uses polemo2-in valid.csv (cached now).
- sjp.pl: https://sjp.pl/sl/growy/ -> `sjp-20261204.zip` (8.6 MB, `slowa.txt`, GPL 2 or CC BY 4.0); https://sjp.pl/sl/odmiany/ -> `sjp-odm-20261204.zip` (12.8 MB, inflected forms, CC BY 4.0). File names carry the release date. Documented in `corpora.SJP_SOURCES`. Downloaded growy once to /tmp/sjp12/sjp.zip (not in the repo) for the live test.
- Tests: 9 passed (`test_corpora_sentiment.py` offline, `test_corpora_live.py`). Pylint 10.00/10 on all four files (test files with import-error/no-name-in-module disabled: pylint cannot resolve the `ai_platform` package path, as for neighbouring tests).

## Packages installed
textblob 0.20.1 (dry-run clean, Back-End venv check printed nothing). NLTK corpora (lite) downloaded to ~/nltk_data for noun phrases.

## Skipped
- `clarin-pl/polemo2-official` and Wikipedia loader not run live (Wikipedia covered by task 11 tests of the same API).
- SJP odmiany entries are loaded as raw lines, not parsed into base form plus forms.

## Follow-ups
TODO.md item (v): connect `Corpus` to `TextMining`, parse SJP odmiany.
