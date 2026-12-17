# Tutorial 4: knowledge, from a graph to reasoning and validation

Build a small knowledge graph, query it with SPARQL, derive new facts with an OWL reasoner, and
check the data against SHACL shapes. The four tools answer different questions:

| Tool | Question it answers |
|---|---|
| SPARQL | what is in the graph (and what follows by walking it)? |
| OWL reasoner | what must also be true, given the class definitions? is the model consistent? |
| SHACL | does the data have the shape we require (a field is present, has the right form)? |

Needs `.venv.ai313` (rdflib, owlready2, pySHACL) and Java for the reasoner (HermiT; Java 21 here).
No server, no network.

Run it: `python scripts/run_tutorial.py doc/tutorials/04_knowledge.md` executes every block top
to bottom and writes the real output under it.

## 1. Build the graph

Names are short strings: `KnowledgeGraph` puts them in its namespace. A triple whose object is
text, not a thing, is added with `literal=True`.

```python
from ai_platform.backend.service_layer.ai_algorithms import KnowledgeGraph

RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
kg = KnowledgeGraph()
kg.add_triples([
    ("anna", RDF_TYPE, "Person"), ("bob", RDF_TYPE, "Person"), ("carl", RDF_TYPE, "Person"),
    ("atlas", RDF_TYPE, "Project"), ("borealis", RDF_TYPE, "Project"),
    ("anna", "leads", "atlas"), ("bob", "worksOn", "atlas"),
    ("carl", "worksOn", "atlas"), ("carl", "worksOn", "borealis"),
    ("anna", "manages", "bob"), ("bob", "manages", "carl"),
])
kg.add_triples([("anna", "email", "anna@example.com"), ("bob", "email", "bob@example.com")],
               literal=True)
print(len(kg), "triples")
print("path anna -> carl:", kg.shortest_path("anna", "carl"))
print("around bob:", sorted(kg.neighbours("bob")))
```

```text
13 triples
path anna -> carl: ['anna', 'bob', 'carl']
around bob: [('in', 'manages', 'anna'), ('out', 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type', 'Person'), ('out', 'manages', 'carl'), ('out', 'worksOn', 'atlas')]
```

## 2. SPARQL

`query` runs a SELECT and returns rows as dictionaries. The prefix `kg:` is already bound.
`SERVICE` and `FROM` are refused, so a query written by a model cannot reach out of the process.

```python
rows = kg.query("""
    SELECT ?person ?project WHERE {
        ?leader kg:leads ?project .
        ?person kg:worksOn ?project .
    } ORDER BY ?person""")
print("people on a led project:", rows)

# a property path: everyone below anna in the management chain, however deep
below = kg.query("SELECT ?p WHERE { kg:anna kg:manages+ ?p } ORDER BY ?p")
print("below anna:", [r["p"] for r in below])

# an aggregate: how many projects each person works on
counts = kg.query("""SELECT ?p (COUNT(?x) AS ?n) WHERE { ?p kg:worksOn ?x }
                     GROUP BY ?p ORDER BY DESC(?n)""")
print("projects per person:", counts)
```

```text
people on a led project: [{'person': 'bob', 'project': 'atlas'}, {'person': 'carl', 'project': 'atlas'}]
below anna: ['bob', 'carl']
projects per person: [{'p': 'carl', 'n': 2}, {'p': 'bob', 'n': 1}]
```

## 3. OWL reasoning

The graph only says what was written. An ontology also says what the classes **mean**, and the
reasoner draws the conclusions. Here `Parent` is defined as a person who has a child; nobody is
told that Anna is a `Parent`.

```python
from ai_platform.backend.service_layer.ai_algorithms.knowledge.ontology import Ontology

onto = Ontology.create("http://example.org/family.owl")
onto.add_class("Person")
onto.add_class("Parent", "Person")
onto.add_class("Robot")
onto.add_property("hasChild", "object", domain="Person", range_="Person")
onto.equivalent_to("Parent", lambda e: e["Person"] & e["hasChild"].some(e["Person"]))
onto.disjoint("Person", "Robot")
anna = onto.add_individual("anna", "Person")
bob = onto.add_individual("bob", "Person")
anna.hasChild = [bob]

print("consistent:", onto.reason())          # runs HermiT (needs Java)
print("classes of anna:", onto.inferred_classes("anna"))
print("classes of bob :", onto.inferred_classes("bob"))
```

```text
consistent: True
classes of anna: ['Parent']
classes of bob : ['Person']
```

`anna` was created as a `Person` only; `Parent` is the reasoner's conclusion. Declaring
`Person` and `Robot` disjoint also lets it catch a contradiction: an individual that is both.

```python
broken = Ontology.create("http://example.org/broken.owl")
broken.add_class("Person"); broken.add_class("Robot"); broken.disjoint("Person", "Robot")
broken.add_individual("rex", "Person")
broken.get("rex").is_a.append(broken.get("Robot"))
print("consistent:", broken.reason())
```

```text
consistent: False
```

## 4. SHACL validation

SHACL does not infer anything: it checks. The shapes below require every `Person` to have exactly
one e-mail address that looks like one. The graph from section 1 gives `carl` no address.

```python
from ai_platform.backend.service_layer.ai_algorithms.knowledge.shacl import validate

SHAPES = """
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix kg: <http://ai-platform.local/kg/> .
kg:PersonShape a sh:NodeShape ;
    sh:targetClass kg:Person ;
    sh:property [ sh:path kg:email ; sh:minCount 1 ; sh:maxCount 1 ;
                  sh:pattern "^[^@ ]+@[^@ ]+\\\\.[a-z]+$" ;
                  sh:message "a person needs exactly one valid e-mail address" ] .
"""
report = validate(kg, SHAPES)
print("conforms:", report.conforms)
for v in report.violations:
    print(f"  {v.focus_node}: {v.message}")
```

```text
conforms: False
  carl: a person needs exactly one valid e-mail address
```

Repair the data and validate again; the second report is the proof that the fix worked, not the
absence of an error message.

```python
kg.add("carl", "email", "carl@example.com", literal=True)
print("conforms after the fix:", validate(kg, SHAPES).conforms)
```

```text
conforms after the fix: True
```

## Which one to use

Use SPARQL to read, SHACL to gate data before it enters the graph, and a reasoner when the
meaning of classes should produce facts you did not write down. A reasoner assumes the data is
**incomplete** (carl having no e-mail is not an error to it), while SHACL assumes it must be
**complete**; that difference is why a model usually needs both.
