# 31_diachrony_first_slice - result

Status: **done** (this first slice; the full diachrony task stays open in TODO.md)
Start: 2026-12-14 02:25 CET. End: 2026-12-14 02:34 CET.
Commit: `90de5bf` feat(text): diachrony first slice.

## What was done

- `code/backend/service_layer/ai_algorithms/text/diachrony.py` (Pylint 10.00/10),
  exported from `ai_algorithms.text`:
  - `split_by_period(corpus, edges)`: a `Corpus` cut into `[from, to)` year slices from the
    `date` metadata. Undated documents and those outside the edges go to `skipped`, so no
    date is guessed.
  - `Diachrony.fit(slices)`: one word2vec per slice (`TextMining.train_word2vec`) plus
    word counts per slice.
  - `Diachrony.semantic_change(a, b)`: orthogonal Procrustes (`scipy.linalg`) on the shared
    words (the most frequent `anchors`), then words ranked by cosine distance.
    `consecutive_change()` does every pair of neighbouring slices.
  - `Diachrony.frequency_change(a, b)`: frequency per million tokens, a log2 ratio
    (add-0.5 smoothed) and a log-likelihood G2 test on the 2x2 table, with a chi2(1)
    p-value.
- `test/basic-structural/static/basic_unit_test/backend/test_diachrony.py`, 3 tests that
  pass with `-n 8`:
  - the synthetic corpus has 10 shared topic clusters of 15 words, and `target` is used
    with cluster 0 in 1850 and with cluster 7 in 1950;
  - `target` ranks first at about 0.65, and the stable words stay at about 0.02;
  - a separate test covers the G2 significance of a word that appears in only one slice,
    and checks that an unchanged word is not significant.
- Real-data demo `scripts/demos/diachrony_wolnelektury.py` (Pylint 10.00/10), with its
  report in `scripts/demos/results/diachrony_wolnelektury.md` and `.html`.

## Decisions

- **The trimmed Procrustes refit is off by default (`trim_rounds=0`).** I added it so the
  rotation would not bend towards the words that moved. On the synthetic test it dropped
  whole clusters from the anchors, and those clusters then came out misaligned at 0.69,
  close to the real change at 0.76. Plain Procrustes separates them (0.65 against 0.02).
  The option is kept, with that reason in a comment.
- **The first synthetic corpus was badly designed and I replaced it.** Only about 31 words
  were shared, in 20 dimensions, so Procrustes could fit almost anything, and the target's
  contexts did not exist in the other slice. Two attempts with it failed (`pies` and then
  `w15` ranked first). The test now uses a shared vocabulary in topic clusters.
- **`supports_diachronic` stays `False`.** It is a capability of an NLP provider (Stanza,
  spaCy under `code/common/nlp/`). This is a corpus-level method that no provider wraps
  yet, and setting the flag would claim a provider does something it does not.
- The demo is not run as a test. It needs the network on first use and a model trained on
  7.7 MB of text, so it is a script.

## Real data used

Wolne Lektury plain texts (`https://wolnelektury.pl/media/book/txt/<slug>.txt`). Sizes
were checked with HTTP HEAD first: 13 books, **7.7 MB** in total, cached in
`/tmp/aip_diachrony/`. That cache is lost on reboot, and the script downloads it again if
it is missing.

- 1500-1699: Rej (Żywot człowieka poczciwego), Modrzewski (O poprawie Rzeczypospolitej),
  Skarga (Kazania sejmowe), Stryjkowski (Kronika), Dembołęcki (Pamiętniki o
  lisowczykach), W. Potocki (Transakcja wojny chocimskiej), the letters of Jan Kazimierz,
  and Pasek (Pamiętniki). 1975 paragraphs.
- 1880-1925: Prus (Lalka, both volumes), Sienkiewicz (Bez dogmatu), Reymont (Ziemia
  obiecana vol. 1), Żeromski (Przedwiośnie). 15876 paragraphs.
- Settings: vector_size 100, window 5, min_count 30, epochs 10, a short Polish stop list,
  tokens of at least 3 characters.

Top semantic changes, seed 0: państwo 0.655, skoro 0.605, przyszło 0.599, pisał 0.576,
wielką 0.575, naprzód 0.561, przeciw 0.541, także 0.541, pisze 0.533, wolno 0.523.
`państwo` is a real, known shift: in the old texts it means realm or dominion, in the novels
mostly the polite "państwo" (Mr and Mrs, you).

How stable that is: państwo, wielką, skoro, pisał, przyszło and także are in the top 10
for seeds 0, 1 and 2. The rest of the top 10 changes from seed to seed, and with seed 2
`wielką` comes before `państwo`.

Top frequency changes (G2): wokulski, tedy, nawet, panna, król, jestem, wojsko, chwili,
izabela, potym. These mix three effects:

- character names (Wokulski, Izabela);
- the topic and genre of the books (war and king against money and drawing rooms);
- old spelling and forms (tedy, potym, mię).

None of this separates real language change from those three effects. That needs a genre
control, spelling normalisation and lemmatisation, all listed below.

## Skipped and why

- No packages were installed: gensim and scipy are already in `.venv.ai313`. No Docker,
  no LLM, no paid API.
- Spelling normalisation, lemmatisation, more than two slices and an average over seeds
  are not done. They are each a task of their own and went to TODO.md, section
  "Diachrony (z22)".

## Follow-ups (also in TODO.md, Diachrony section)

1. Normalise the old spelling (`potym`, `mię`, `tedy`, `okazyjej`).
2. Average over seeds or bootstrap, and report the spread.
3. More than two slices, and a genre control.
4. Lemmatised counts (Morfeusz 2), so `państwo` and `państwa` count together.
5. A provider with `supports_diachronic=True` once the above is stable.
