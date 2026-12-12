G15: ontologies and Wikimedia.
- Install `owlready2`, `linkml`, `pyoxigraph` (dry-run each; pySHACL, pronto, rdflib,
  SPARQLWrapper, wikipedia-api, neo4j driver are installed; Java is available for
  owlready2's HermiT/Pellet).
- Extend `ai_algorithms/knowledge/`: `ontology.py` (owlready2: load/create OWL, run the
  reasoner, inferred classes, consistency), `shacl.py` (validate a KnowledgeGraph with
  SHACL shapes), `wikimedia.py` (Wikidata SPARQL query helper with a User-Agent and
  timeout; Wikipedia page text and links in pl/en; Wiktionary entry text).
- Unit tests offline (small ontology, small shapes); live tests for Wikidata/Wikipedia
  that skip without network.
