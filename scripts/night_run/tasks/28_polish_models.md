TODO follow-ups: better Polish models (downloads allowed; check sizes with the Hub API first and
record them; prefer safetensors; skip anything over 2.5 GB).
- Polish handwriting for TrOCR: search the Hub for TrOCR or VisionEncoderDecoder models fine-tuned on
  Polish handwriting; if one exists, make it selectable in `ocr/ocr.py` and test on a synthetic line
  with diacritics rendered in a handwriting-like font if one is installed (else a regular font).
  If none exists, record the search and the closest candidates.
- Polish NLI zero-shot: compare 2-3 larger multilingual NLI models (e.g. mDeBERTa-v3-base-xnli,
  xlm-roberta-large-xnli) against the current default on a small Polish set you build (20 sentences,
  4 labels). Write the table (accuracy, seconds, size) into the result file and an HTML+MD report under
  `doc/report/benchmarks/<date>/`; make the best size/quality choice the documented recommendation.
