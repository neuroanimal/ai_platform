TODO: plug `Corpus` (text/corpora.py) into `TextMining` and the diachrony modules:
`TextMining` methods accept a `Corpus` as well as a list of strings; diachrony takes a Corpus and a
slicing rule (by year range). Fix the lemma vote that picks `tenze` for `ten` (prefer the lemma equal
to the form when Morfeusz offers it, then the most frequent). Tests for both.