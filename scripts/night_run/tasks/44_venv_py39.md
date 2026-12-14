Old-Python venv approved by Greg (2026-12-14): `/home/estagrz/repo/.venv.ai39`, Python 3.9.
- `uv python install 3.9` (uv is in .venv.ai313 or install it there; record download size), then a plain venv
  (no links, no constraints), `-e <repo> --no-deps` (if ai_platform's requires-python blocks it, add the
  repo's `code` dir via a .pth file instead and record that), pytest.
- Install, dry-run with `--report` first and record sizes: `auto-sklearn` (needs `swig`, `setuptools<58`
  for its sdist; scikit-learn 0.24.2 has cp39 wheels), `polyglot` (needs PyICU, pycld2, morfessor; PyICU
  needs ICU headers - if they are missing and there is no sudo, try a prebuilt PyICU wheel; record failure
  otherwise), `allennlp` (pins old torch; use the CPU torch wheel index). Disk: stop under 100 GB free on
  /mnt/c; this venv may take up to ~5 GB.
- Wire: the `autosklearn` backend of `automl/automl.py` verified for real; `text/polyglot_nlp.py`
  (language detection, NER, transliteration, morphology where models download is small - Polyglot
  models are per language; fetch only pl and en, record sizes); AllenNLP: one small working pipeline
  (e.g. a pretrained predictor if a light one still downloads, else a minimal model trained on a toy
  set) as `text/allennlp_wrapper.py`. Tests skip outside this venv. Document in PYTHON_VERSIONS.md.