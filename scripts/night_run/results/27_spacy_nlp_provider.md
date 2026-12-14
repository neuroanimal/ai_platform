# 27_spacy_nlp_provider

Status: done (with the limits below)
Commit: fe71889
Start 01:21, end about 01:35 (2026-12-14)

## Done
- `code/common/nlp/provider/spacy_provider.py`: `SpacyProvider` (ids `spacy-pl`, `spacy-en`),
  layers SEGMENTATION, MORPHOLOGY (lemma, UPOS, xpos, UD feats), DEPENDENCY_SYNTAX; same
  Token / Sentence / DependencyRelation classes as Stanza, same `validate_provider_*` conformance
  call, lazy `initialize()` / `close()`, no downloads.
- `spacy_factory.py`: `SpacyEngineAdapter` (engine `spacy`, option `morfeusz`), exported in
  `provider/__init__.py` with `SpacyProvider`.
- Optional Morfeusz 2 (Polish): all context-free analyses of each token in
  `provider_native["morfeusz_alternatives"]`, not disambiguated.
- Tests `config/test_env/test_nlp_spacy_provider.py` (12): real pl_core_news_sm/md and
  en_core_web_sm/lg through conformance, structural and graph validation, token spans, partial and
  strict layer requests, lifecycle, factory rejections, Morfeusz. Plus existing provider tests:
  76 passed. Pylint 10.00/10.

## Decisions
- NER: the canonical model has no entity class and no layer. Not declared as a layer; entities are in
  `analysis.metadata["named_entities"]` (label, char span, token ids), capabilities say so.
  Changing the shared model was out of scope.
- English dependency labels are ClearNLP, so `DependencyLayer.PROVIDER_NATIVE`, scheme "ClearNLP";
  Polish ones are UD.
- Whitespace-only spaCy tokens are not mapped; no multiword tokens exist in spaCy.
- The task said "add to the parametrised tests": existing Stanza tests are not parametrised (fake
  pipelines, Stanza specific), so a new test file runs the same checks over the spaCy models.
- `analyze_in_context` (stage 8D timeouts) and shared pipelines through ResourceManager are not
  implemented; the provider works under the lifecycle through `analyze`.

## Packages installed
None. No downloads, no Docker. Back-End venv check after tests: nothing changed.

## Follow-ups
In `TODO.md` (entity model, execution contract, LinguisticAnalyzer on top of the provider, UD for English).
