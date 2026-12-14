# 37_diachrony_stability - result

Status: **done** (the parts that need no new data; bootstrap, more slices and genre control stay open)
Start: 2026-12-14 03:27 CET. End: about 03:55 CET.
Commit: `7abc133` feat(text): diachrony spelling rules, lemmas and multi-seed stability.

## What was done
- `text/diachrony_prep.py`: `normalise_spelling` (rule table written from the most frequent
  words Morfeusz does not know in both slices: potym, mię, wszytko, xiążę, okazyją, czem, takiem ...;
  lexical archaisms such as tedy only with `lexical=True`), `Lemmatizer` and `lemmatise_texts`
  (Morfeusz 2 lemma chosen by corpus vote, because Morfeusz does not rank readings).
- `text/diachrony_stability.py`: `stable_semantic_change` trains per seed, ranks all shared
  words, reports mean rank, rank sd, mean distance, seeds in top N, stable flag and mean Jaccard of the
  per-seed top lists. `Diachrony.fit(..., train=False)` added (counts only) for frequency on lemmas.
- Demo `scripts/demos/diachrony_stability_wolnelektury.py` and report
  `scripts/demos/results/diachrony_stability_wolnelektury.md/.html`; the task 31 report got a
  before/after section.
- Tests `test_diachrony_prep.py` (18 cases incl. the old diachrony tests: 21 passed with both files; 18 in
  the last run of the new file alone). Pylint 10.00/10 on all touched Python files.

## Results (5 seeds, top 30, one run per variant)
- Overlap of per-seed top lists 0.50 (raw) to 0.61 (normalised); stable words 13 to 16.
- Reproducible: państwo (mean rank 1.2 to 1.4), wielką, skoro, pisał, przyszło, także ...; the
  rest of the top 30 is not. Frequency list: tedy, potym, mię before; only tedy after.

## Decisions and open points
- `supports_diachronic` stays False: it is a provider capability, none wraps this, and no genre
  control shows the stable words are language change and not genre (many are common words).
- Seeds measure training noise only; a bootstrap over documents would measure sampling noise (open).
- Lemma vote is a heuristic and errs (`ten` becomes `tenże`); a tagger-based disambiguation would be better.
- The 0.50 to 0.61 difference comes from one run each and is not tested for significance.
- `tem`, `czemu` etc. are guarded against rules by `PROTECTED` and a test.

## Skipped
No packages installed, no downloads (corpus cached in /tmp/aip_diachrony), no Docker, no LLM, no paid API.
