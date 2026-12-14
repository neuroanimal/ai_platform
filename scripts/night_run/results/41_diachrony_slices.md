# 41_diachrony_slices - result

Status: **done** (the question was answered: the data does NOT support a stable diachronic signal)
Start: 2026-12-14 08:02 CET. End: about 08:35 CET.

## What was done
- `text/diachrony_bootstrap.py`: `bootstrap_semantic_change` (resamples documents, or whole groups
  such as books, with replacement; trains per replicate with its own seed; per word mean rank,
  rank sd, mean distance, share in top N; top-list Jaccard overlap and mean Spearman rho) and
  `beyond_baseline` (stable words that no baseline has in its top list). Exported in the text package.
- Test `test_diachrony_bootstrap.py` (2 passed); Pylint 10.00/10 on module, test and demo.
- Demo `scripts/demos/diachrony_slices_wolnelektury.py`; report `doc/report/diachrony_slices.md/.html`
  (absolute: /home/estagrz/repo/github/ai_platform/doc/report/diachrony_slices.html).
- Corpus: Wolne Lektury API, Polish originals (language pol, no translators), epoch as the date proxy
  (the API has no year): Barok 17th, Oswiecenie 18th, Romantyzm+Pozytywizm 19th; kind Epika in all three,
  each cut to about 2.3 MB (270k to 307k tokens). Baseline in Romantyzm: Epika vs Liryka and vs Dramat.
- 20 replicates per unit (paragraph, book), top 30, stable = in top list in at least 80 % of replicates.

## Result
- Top-list overlap: paragraphs 0.11 (17th to 18th), 0.11 (18th to 19th), baselines 0.09 and 0.08;
  books 0.05, 0.06, baselines 0.05, 0.07. Transitions are no more stable than genre differences.
- Stable words: 0 and 1 (`poki`, 18th to 19th, paragraph unit only), baselines 0; book unit 0 everywhere.
- Decision: `supports_diachronic` stays **False** (rule printed in the report).
- Earlier seed-only stability (0.50 to 0.61) was an overestimate: it measured training noise only.

## Caveats
- Epoch is not a year; Barok prose is only 5 books (Pasek, Dembolecki, Potocki, ...), so book-level
  resampling of that slice is very coarse. Slices of 2.3 MB are small for word2vec (min_count 30).
- No lemmas in this run; rule thresholds (80 %, 5 words) are my choice, recorded in the report.

## Downloads and installs
No packages installed. Downloaded from wolnelektury.pl: catalogue JSON and book details (about 12 MB, cached
in /tmp/aip_diachrony41), 15 MB of plain texts. Total about 27 MB; no Docker, no LLM, no paid API.
`/mnt/c` free space not changed meaningfully (154 GB).

## Follow-ups (also in TODO.md)
Real dates (Polona or book metadata), larger 17th c. slice, 50+ replicates, lemma-based variant.
