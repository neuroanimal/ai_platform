TODO follow-up: spaCy as a provider under the NLP provider contract.
- Read `code/common/nlp/provider/` (protocol, capabilities, stanza_provider.py, stanza_factory.py,
  validation/conformance.py) fully before writing anything.
- Add `spacy_provider.py` (+ factory) mapping spaCy pl/en models (pl_core_news_sm/md, en_core_web_sm/lg
  are installed) to the same model classes as Stanza: segmentation, morphology (lemma, UPOS, feats),
  dependency syntax, named entities. Declare capabilities honestly.
- It must pass the existing conformance suite the way the Stanza provider does; add the provider to
  those parametrised tests. Optionally enrich Polish morphology with Morfeusz 2 alternatives.
