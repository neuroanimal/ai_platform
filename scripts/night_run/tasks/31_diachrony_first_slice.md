TODO: diachrony (z22) - a first, honest slice; the full task is multi-day.
- Method module `ai_algorithms/text/diachrony.py`: given a corpus split into time slices
  (`Corpus` documents with a date, task 12), train word2vec per slice (`TextMining.train_word2vec`),
  align consecutive spaces with orthogonal Procrustes on shared frequent words, and rank words by
  cosine distance across slices; plus frequency change per slice with a significance test.
- Unit tests on a synthetic corpus where one word's context is changed on purpose (it must rank first).
- Real data demo only if small (< 200 MB total): e.g. Polish Wikisource texts from two centuries, or
  Wikipedia article revisions years apart. Write what was used and the top changed words to the result.
- Expose `supports_diachronic` only if it is real; otherwise leave it False and say why.
