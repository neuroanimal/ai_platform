G8: documents to Markdown and PII.
- Install `markitdown` and `presidio-analyzer presidio-anonymizer`; spaCy model
  `en_core_web_lg` via `python -m spacy download` (pl models are installed).
- `ai_algorithms/text/documents.py`: `to_markdown(path_or_url)` with MarkItDown
  (PDF, DOCX, XLSX, PPTX, HTML); test with files you generate (python-docx/openpyxl
  are available, a small PDF via matplotlib's PdfPages).
- `ai_algorithms/text/pii.py`: `PIIDetector` (Presidio) with English (en_core_web_lg)
  and Polish (pl_core_news_md) NLP engines and custom Polish recognizers with checksum
  validation: PESEL, NIP, REGON, Polish IBAN, phone numbers; `detect(text, language)`
  and `anonymize(text, language, operator=replace|mask|hash)`.
- Unit tests: valid and invalid PESEL/NIP checksums, Polish and English sentences.
