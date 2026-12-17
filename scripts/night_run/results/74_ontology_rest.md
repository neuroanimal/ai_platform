# 74_ontology_rest

Status: partial (Pellet could not be run)
Start 11:24, end about 11:35 (2026-12-17).

## Done
- `Ontology.reason(reasoner, infer_property_values=None)`: new option; default unchanged (on for Pellet, off for HermiT).
- `test/functional/integration_test/test_ontology_live.py`:
  - persistent Oxigraph store on `tmp_path`: write, close, reopen, SPARQL query, shortest path - passed;
  - remote-IRI `Ontology.load` with FOAF (`http://xmlns.com/foaf/spec/index.rdf`, HEAD: 44209 bytes) - passed, class Person found;
  - HermiT with `infer_property_values=True` writes the inverse property value - passed;
  - Pellet (inferred class and property values; inconsistency reported as False) - SKIPPED.
- Pylint 10.00/10 for the test file and ontology.py.

## Not done and why
- Pellet: owlready2 0.51 `pellet/jena-arq-fixed2.10.0.jar` contains class files of major version 69 (Java 25); installed Java is 21,
  so Pellet fails with `UnsupportedClassVersionError`. The tests skip on exactly that error (any other error fails). Needs a JDK 25
  (not installed; no sudo, metered network). Not verified that Java 25 makes it work.
- Wine ontology as remote source rejected: no Content-Length in HEAD.

## Packages installed
None. Downloaded: only FOAF, 44 KB.

## Commit
d16e28b (feat(ontology)), TODO.md "Open points" ontology line updated.

## Follow-ups
- Install JDK 25 (or a newer owlready2 whose Pellet runs on 21) and re-run the two Pellet tests.
