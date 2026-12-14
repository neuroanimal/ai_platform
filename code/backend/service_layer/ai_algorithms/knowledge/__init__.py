"""
Knowledge representation: RDF knowledge graph, a rule-based knowledge base,
OWL ontologies (owlready2), SHACL validation, LinkML schemas and Wikimedia helpers.
``OxigraphKnowledgeGraph`` is the same graph on the pyoxigraph store.

Ontology, SHACL, LinkML, Oxigraph and Wikimedia modules import their libraries on first use.
"""
from .knowledge_graph import KnowledgeGraph, DEFAULT_NAMESPACE
from .knowledge_base import KnowledgeBase
from .oxigraph_graph import OxigraphKnowledgeGraph

__all__ = ['KnowledgeGraph', 'KnowledgeBase', 'OxigraphKnowledgeGraph', 'DEFAULT_NAMESPACE']
