TODO diachrony: more than two slices on a real corpus plus a per-genre control.
- Find Polish texts of the 17th, 18th and 19th century with dates (Wikisource categories by century,
  or Polona/Wolne Lektury API). Check sizes first (HEAD); total download at most ~300 MB, prefer plain text.
- Build three slices of comparable size; add a bootstrap over documents (not only seeds) and report
  rank stability; a genre control: compare two genres within one century as a baseline of 'change'.
- Report HTML+MD under `doc/report/` with the stable top words per transition and the baseline.
  `supports_diachronic` only if bootstrap-stable beyond the genre baseline; say which way it went.