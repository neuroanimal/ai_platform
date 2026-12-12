# TODO

## Diachrony (z22) - postponed

Diachronic analysis of a language system: how forms, meanings and usage change
over time. There is no ready-made package worth wrapping; it is our own work on
historical corpora. Today only the marker exists: `AnalysisLayer.DIACHRONY` and
`ProviderCapabilities.supports_diachronic` in `code/common/nlp/`, and the Stanza
provider reports `False`. Steps when it is taken up:

- choose corpora with dates (e.g. Polish: NKJP slices by year, Polona OCR texts,
  the diachronic corpus of Polish (KorBa, 17th-18th c.), Wikipedia revisions);
- normalise historical spelling before analysis (Morfeusz 2 and spaCy expect
  modern Polish);
- semantic change: train word2vec per time slice (`TextMining.train_word2vec`),
  align the spaces (orthogonal Procrustes) and rank words by cosine distance
  between slices;
- frequency change: n-gram counts per slice (`TextMining.ngram_counts`), with
  significance testing;
- expose the result as a provider with `supports_diachronic=True` under the NLP
  provider contract.

## Follow-ups from the 2026-12-12 integration

- spaCy as a provider under the NLP provider contract (`code/common/nlp/provider/`),
  next to Stanza; today `LinguisticAnalyzer` is a direct wrapper outside the contract.
- A Polish handwriting model for TrOCR: the default `microsoft/trocr-small-handwritten`
  is trained on English (IAM) and drops diacritics.
- The Polish NLI zero-shot is weak with the small default model
  (`MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli`); try a larger multilingual NLI model.
- `explainable_ai` imports shap / lime / pgmpy at module level, so every import of
  `ai_algorithms` loads torch and prints a pgmpy FutureWarning; make them lazy like
  TensorFlow (`_optional.installed` / `require`).
- CFG Back-End venv (`~/repo/gerrit/ciqh.pc/backend/.venv`): sentencepiece 0.2.3 needs
  protobuf >= 7 but the venv pins protobuf 6.33.6, so every SentencePiece tokenizer
  (TrOCR, XLM-R, MarianMT conversion) fails there. Not ours to change; the isolated
  `~/repo/.venv.ai313` uses its own sentencepiece 0.2.1.
