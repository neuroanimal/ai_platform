"""
Knowledge representation: RDF knowledge graph, a rule-based knowledge base,
OWL ontologies (owlready2), SHACL validation and Wikimedia helpers.

Ontology, SHACL and Wikimedia modules import their libraries on first use.
"""
from .knowledge_graph import KnowledgeGraph, DEFAULT_NAMESPACE
from .knowledge_base import KnowledgeBase

__all__ = ['KnowledgeGraph', 'KnowledgeBase', 'DEFAULT_NAMESPACE']
