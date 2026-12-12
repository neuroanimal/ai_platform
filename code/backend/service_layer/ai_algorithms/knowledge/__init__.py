"""
Knowledge representation: RDF knowledge graph and a rule-based knowledge base
"""
from .knowledge_graph import KnowledgeGraph, DEFAULT_NAMESPACE
from .knowledge_base import KnowledgeBase

__all__ = ['KnowledgeGraph', 'KnowledgeBase', 'DEFAULT_NAMESPACE']
