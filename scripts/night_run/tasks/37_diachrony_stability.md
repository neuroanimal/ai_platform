TODO "Next" item 3, the parts needing no new data (use the corpus task 31 already downloaded):
spelling normalisation of the old slice (rule table for archaic forms such as `potym`, `mię`, `tedy`,
`-yja`/`-ija`), lemmatised counts with Morfeusz 2, and stability: train over 5 seeds (or bootstrap),
report each word's mean rank and spread, keep only words stable across seeds. Update the report from
task 31 with before/after. `supports_diachronic` stays False unless the results are stable - say why.