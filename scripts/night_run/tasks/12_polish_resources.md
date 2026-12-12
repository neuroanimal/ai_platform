G16: Polish language resources and small NLP extras.
- Install `textblob` (English sentiment / noun phrases) and add it to `text/`.
- `ai_algorithms/text/corpora.py`: loaders returning a common `Corpus` (documents with
  id, text, metadata such as date and source): Hugging Face datasets by name (e.g. a
  small Polish one such as `allegro/klej-polemo2-in` or `clarin-pl/polemo2-official` -
  check what exists), Wikipedia pages by title, local text folders. This is TODO item (v).
- sjp.pl: find the official downloadable word list (sjp.pl/sl/growy or odm), document
  where it is, and add an optional loader that reads it if the file is present; do not
  download more than 50 MB.
