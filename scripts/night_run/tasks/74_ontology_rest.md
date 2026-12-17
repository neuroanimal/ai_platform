TODO "Open points": ontology - Pellet reasoner run (owlready2 ships it; Java is available), `infer_property_values`,
persistent Oxigraph store on disk under a temp dir (open, write, reopen, query). Remote-IRI `Ontology.load` with
a small public ontology (check size with HEAD first, < 5 MB). Tests skip without Java/network.