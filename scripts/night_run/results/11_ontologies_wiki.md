# 11_ontologies_wiki

- Status: done (linkml and pyoxigraph installed only, not wrapped)
- Start 10:45, end 10:49 (2026-12-13)
- Commit: 16e1917

## Done
- `knowledge/ontology.py`: `Ontology` on owlready2 (own World): create/load/save, add_class/property/individual, disjoint, equivalent_to, `reason()` (HermiT default, Pellet option), `is_consistent()` (inconsistency returned as False), inferred classes/subclasses, unsatisfiable classes.
- `knowledge/shacl.py`: `validate(KnowledgeGraph, shapes)` -> `ShaclReport` with `ShaclViolation` list (pySHACL).
- `knowledge/wikimedia.py`: `wikidata_query`, `wikipedia_page` (text + links, pl/en), `wiktionary_entry`; User-Agent and timeout on every request; `WikimediaError`.
- Tests: `test/basic-structural/static/basic_unit_test/backend/test_ontology_shacl_wikimedia.py` (offline, HermiT run with Java 21, fake HTTP) and `test/functional/integration_test/test_wikimedia_live.py` (skips without network). 10 passed (live ones ran with network).
- Pylint 10.00/10 on new modules and tests.

## Packages installed (dry-run first, no conflicts)
owlready2 0.51, pyoxigraph 0.5.14, linkml 1.11.1 (+ linkml-runtime, pyshex, sphinx 9.2.0 and other dependencies). The Back-End venv check (find -newer marker) printed nothing.

## Skipped / not verified
- linkml and pyoxigraph: installed as asked but no wrapper (task listed only the three modules). Not imported in any test.
- Pellet reasoner not run; remote ontology IRIs not tested.
- No Docker used.

## Follow-ups
Recorded as item 0e in TODO.md.
