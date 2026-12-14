# 30_ontology_open_items

Status: done
Start 02:11, end about 02:27 (2026-12-14).

## Done
- 0d: `common/evaluation/ragas_adapter.py` accepts `ragas.metrics.collections` metrics (ragas 0.4.4).
  They are not accepted by `ragas.evaluate`, so they are scored per sample with `ascore`, all in one
  event loop (one `asyncio.run` per metric gave "Event loop is closed" with async clients).
  Old-style metrics still go through `evaluate`; both can be mixed. The live test
  (`test_eval_live.py::test_ragas_with_ollama_judge`) now uses `AnswerCorrectness` and `AnswerRelevancy`
  with gemma3:4b and bge-m3 through Ollama's OpenAI endpoint: passes with
  `-W error::DeprecationWarning:ragas`. Unit test with a fake collections metric added; 29 adapter tests pass.
- 0e: `knowledge/oxigraph_graph.py` (`OxigraphKnowledgeGraph`, subclass of `KnowledgeGraph`, in memory or
  persistent via `path`; `.graph` is an rdflib snapshot so `shacl.validate` works). One parametrised test runs
  the same assertions on both backends.
- 0e: `knowledge/linkml_schema.py`: `to_owl`, `to_shacl`, `to_python`, `validate_data`, `class_names`.
- 0e: `knowledge/wikimedia.py`: per-host rate limit (0.5 s), retries with exponential backoff on 429/5xx and
  connection errors (honours `Retry-After`, 404 not retried), `wikidata_search` (wbsearchentities).
  One real request checked by hand (Adam Mickiewicz, pl): correct hit; no live test added.

## Skipped
- Pellet, `infer_property_values`, remote-IRI `Ontology.load`, persistent Oxigraph path: not part of the
  stated task, left in TODO 0e.
- `AspectCritic` has no collections equivalent; the live test uses `AnswerCorrectness` instead (different metric).

## Packages installed
None. No Docker containers. Nothing downloaded except one Wikidata search response.

## Tests
`test_knowledge_open_items.py` 10 passed (also with DeprecationWarning as error), `test_ontology_shacl_wikimedia.py`
and `test_ai_algorithms_extensions.py` still pass (41 passed in the combined run before the last small fixes).
Pylint 10.00/10 on every touched file.

## Commit
See `git log` (feat(knowledge) commit, then the result commit).

## Follow-ups
- `ragas_adapter.py` docstring still says "not verified against an installed RAGAS"; it now is (0.4.4), left unedited.
