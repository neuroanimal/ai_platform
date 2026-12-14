from ai_platform.backend.service_layer.ai_algorithms.knowledge.ontology import Ontology

onto = Ontology.create("http://example.org/zoo.owl")
onto.add_class("Animal"); onto.add_class("Dog", "Animal"); onto.add_class("Cat", "Animal")
onto.disjoint("Dog", "Cat")
onto.add_individual("rex", "Dog")
print("consistent:", onto.reason())                       # needs Java (HermiT)
print("classes of rex:", onto.inferred_classes("rex"))
