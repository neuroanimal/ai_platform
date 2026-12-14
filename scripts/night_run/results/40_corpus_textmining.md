# 40_corpus_textmining

- Status: done
- Start 2026-12-14 07:59, end about 08:10
- Done:
  - `TextMining` methods (tfidf_top_terms, document_similarity, ngram_counts, lda_topics, train_word2vec, keywords) accept a `Corpus` as well as a list of strings (`as_texts` helper in `text_mining.py`).
  - `Diachrony.fit(corpus, edges=[...])` slices a `Corpus` by year with `split_by_period`; skipped document ids go to `Diachrony.skipped`; a Corpus without `edges` raises ValueError.
  - `lemmatise_texts` accepts a `Corpus` for `texts` and `reference`.
  - Lemma vote: a candidate equal to the form wins first (`ten` stays `ten`), then votes, then alphabetical.
- Decision: I could not reproduce `tenze` for `ten` with real Morfeusz (it offers only `ten`), so the tie-break is tested with a fake Morfeusz; the real cause in the demo corpus was not verified.
- Tests: `test/basic-structural/static/basic_unit_test/backend/test_corpus_textmining.py` (7 tests); with test_diachrony, test_diachrony_prep and test_ai_algorithms_extensions: 55 passed. Pylint 10.00/10 on changed files.
- Packages installed: none. Downloads: none.
- Follow-ups: re-run the Wolne Lektury demo to check the real lemma of `ten`.
- Commit: 3c8c635
