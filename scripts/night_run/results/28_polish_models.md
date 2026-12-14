# 28_polish_models

Status: done (xlm-roberta-large comparison skipped, see below). Start 01:26, end about 02:05, 2026-12-14.

## Polish TrOCR
- Hub search (trocr polish, polish handwriting, htr polish): `PET3R12/trocr-base-polish-handwriting`
  (VisionEncoderDecoder, safetensors 1336 MB, MIT, no model card), `meldynamics/polish-metrical-htr-experimental`
  (2439 MB, historical metrical books, not downloaded), `slawa188/trocr-polish-latin-cursive-galicia-lora`
  (LoRA 49 MB on the previous one, not tried), `IHPAN/LightOnOCR-2-1B-htr-polish-1` (different architecture).
- Downloaded PET3R12 (1.3 GB). Selectable: `OCR(htr_model="polish")` (alias table `HTR_MODELS` in `ocr/ocr.py`;
  any other value is still a Hub id or path; default unchanged).
- Test on printed lines with diacritics (no handwriting font installed; Lato, DejaVu Sans, Liberation Serif):
  English default "Zażółć gęślą jaźń" -> "zazoticgeslajazh ." (no diacritics); Polish model -> "Zamolajani",
  "Zawiczegelę", "Zawolczajcziem"; "Mała łódź płynie" -> English "Matatodzptyne", Polish "Matałodzypyne".
  So the Polish model does emit Polish letters, but neither reads printed text correctly (both are
  handwriting models). Real handwriting was not available: not verified on it.

## Polish NLI
Table (20 sentences, 4 labels, CPU): default MiniLM 16/20, 0.7 s, 428 MB; mDeBERTa-v3-base-xnli-multilingual-nli-2mil7
20/20, 25 s, 558 MB; Polish and English hypothesis templates equal. Recommendation documented in `zero_shot.py`
docstring and `doc/report/benchmarks/2026-12-14/` (HTML, MD, JSON, README). `joeddav/xlm-roberta-large-xnli`
(2244 MB) skipped: with the 1.3 GB TrOCR model it would exceed the 5 GB per task budget on a metered network.

## Downloads (network is metered)
- TrOCR 1336 MB needed, but about 2.4 GB were transferred: `snapshot_download` (httpx2) stalls/restarts and left
  two partial files; I deleted my own duplicate partial and finished with `curl -C -` (sha256 verified).
  Also about 1 GB of that is wasted. mDeBERTa 558 MB via curl (sha256 verified). Total about 3.0 GB.
- Known fault: the Hub client in this venv fails on gzip-encoded small files (`httpx2 ... process() takes no
  keyword arguments`) and stalls on xet-backed big files; config.json and tokenizer.json of the TrOCR model were
  fetched with `curl --compressed` and copied into the cache snapshot by hand. /mnt/c free: 158 GB -> 156 GB.
- No pip installs; Back-End venv untouched. No Docker, no paid APIs.

## Files / commit
Changed: `ocr/ocr.py`, `text/zero_shot.py` (docstring), `TODO.md`; new: `scripts/benchmarks/polish_nli_benchmark.py`,
`test/functional/integration_test/test_polish_models.py` (3 tests pass, skip when not cached),
`doc/report/benchmarks/2026-12-14/*`. Existing ocr/zero-shot integration tests: 7 passed.
Pylint: only import-error messages (package not resolvable when pylint runs from the repo root); no other messages.

## Follow-ups
Real handwriting scans for the Polish TrOCR; xlm-roberta-large when the network allows; consider mDeBERTa as default NLI;
fix or replace the Hub download path in the venv.
Commit: 2b41ba4
