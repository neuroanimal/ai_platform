# 05_documents_pii

- Status: done
- Start 2026-12-13 00:45, end about 00:58
- Commit: 45e91ed

## Done
- `text/documents.py`: `to_markdown(path_or_url)` (MarkItDown; FileNotFoundError for missing local path).
- `text/pii.py`: `PIIDetector` (en_core_web_lg + pl_core_news_md), `detect(text, language)`,
  `anonymize(text, language, operator=replace|mask|hash)`. Custom recognizers with checksum
  validation: PL_PESEL, PL_NIP, PL_REGON (9/14), PL_IBAN (mod 97), PL_PHONE_NUMBER. Failed checksum = dropped.
- Polish NER labels (persName, placeName, orgName) mapped to Presidio entities, otherwise Jan Kowalski is not found.
- Exported in `text/__init__.py`. Tests: `test_documents_pii.py` (14 passed; PDF, DOCX, XLSX, PPTX, HTML generated in tmp).
- Pylint 10.00/10; optional-imports test still passes.

## Installed (.venv.ai313)
markitdown[pdf,docx,xlsx,pptx] 0.1.10, presidio-analyzer 2.2.362, presidio-anonymizer 2.2.363 (+ phonenumbers, magika, mammoth,
markdownify, tldextract), spaCy model en_core_web_lg 3.8.0. dry-run first: no constraint conflict. The Back-End venv check
(find -newer marker) printed nothing after the pip installs; the spaCy download came after that check, and the final check was clean too.

## Known limits / follow-ups
- Constructing PIIDetector takes about 20 s (loads two spaCy models); reuse one instance.
- Presidio also reports its generic PHONE_NUMBER, IBAN_CODE, CREDIT_CARD (false positive on part of a Polish IBAN) and URL (on e-mail domain)
  alongside the Polish entities; overlaps are not merged in detect(). anonymize() resolves overlaps itself.
- Polish phone has no checksum (score 0.6, 9 digits starting 2-8): any 9-digit number starting 2-8 matches.
- REGON 9-digit can collide with other 9-digit numbers that pass mod 11 (about 1 in 11).
- Not added to the MCP server / CLI.
