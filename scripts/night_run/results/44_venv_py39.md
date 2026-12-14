# 44_venv_py39

Status: partial (auto-sklearn and AllenNLP done; Polyglot model tools not verifiable)
Start 2026-12-14 11:47, end about 12:25.

## Done
- `uv python install 3.9` (3.9.25, 86 MB on disk), plain venv `/home/estagrz/repo/.venv.ai39` (1.4 GB; /mnt/c 153 to 152 GB free).
- ai_platform wired by copying the editable finder and .pth files from .venv.ai311 (`-e` blocked by requires-python >= 3.13).
- auto-sklearn 0.15.0 installed (pins numpy 1.23.5, scipy 1.9.3, pandas 1.5.3, scikit-learn 0.24.2; dry-run without pins chose numpy 2.0.2). Backend `autosklearn` verified for classification and regression. Fixed in automl.py: `memory_limit=None` fails an assert in 0.15 (now 3072).
- polyglot 16.7.4 + PyICU 2.17 (built against system ICU 74.2 headers) + pycld2 + morfessor: `text/polyglot_nlp.py` language detection, sentences, words verified.
- allennlp 2.10.1, torch 1.11.0+cpu (161 MB) and torchvision (14 MB) from the CPU index; needed `pydantic<1.9` and `typing-extensions==4.5.0`. `text/allennlp_wrapper.py`: toy text classifier trained with AllenNLP components, verified.
- Tests `test/functional/integration_test/test_py39_venv_live.py`: 4 passed in .venv.ai39, 4 skipped in .venv.ai313. Pylint 10.00 on changed files. VERIFIED matrix and PYTHON_VERSIONS.md updated.

## Skipped and why
- Polyglot pl and en models (NER, transliteration, morphology; about 1 MB in total): server polyglot.cs.stonybrook.edu returns 403 for every path, Wayback has only the index (checked HTTP and HTTPS, Google storage also 403). NER, transliterate and morphemes are written but unverified; they raise a clear RuntimeError.
- allennlp-models pretrained predictors not installed (large downloads); toy training used instead.

## Downloads over 100 MB
torch 1.11.0+cpu 161 MB. Nothing else over 100 MB.

## Back-End venv
Not touched (nothing installed in .venv.ai313).

## Follow-ups
- Find another source for Polyglot models (a mirror or an old pip cache) to verify NER and transliteration.
- Optional: allennlp-models with one light pretrained predictor, if the storage bucket still serves it.

Commit: ae9dd6e
