TODO 0d and 0e.
- 0e: wrap `linkml` (YAML schema -> OWL/SHACL/Python, validate data against a schema) and `pyoxigraph`
  (fast local SPARQL store as an alternative backend of `KnowledgeGraph`, same tests); Wikimedia helpers:
  retries with backoff, polite rate limiting, and a Wikidata entity search helper (wbsearchentities).
- 0d: move RAGAS imports to `ragas.metrics.collections` (no deprecation warnings), keep tests green.
