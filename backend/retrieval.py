"""
Candidate retrieval entry point forwarding to src.retrieval
"""
from src.retrieval import retrieve_candidates, EmbeddingService

__all__ = ["retrieve_candidates", "EmbeddingService"]
