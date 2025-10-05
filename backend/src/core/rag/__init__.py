"""
RAG (Retrieval-Augmented Generation) module for Strands Agents CodeDoc QA
"""

from .pipeline import RAGPipeline

# Global RAG pipeline instance
rag_pipeline = RAGPipeline()

__all__ = ["RAGPipeline", "rag_pipeline"]
