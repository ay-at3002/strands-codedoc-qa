"""
BGE reranker for improving search result quality
Uses specialized reranking models to reorder search results by relevance
"""

import numpy as np
from typing import List, Dict, Any, Optional
from sentence_transformers import CrossEncoder

from ...config.settings import settings


class BGEReranker:
    """
    BGE-based reranker for improving search result quality

    Uses cross-encoder models that consider query-document pairs
    for more accurate relevance scoring than bi-encoder embeddings
    """

    def __init__(self, model_name: str = "BAAI/bge-reranker-base"):
        """
        Initialize the reranker

        Args:
            model_name: Name of the reranking model to use
        """
        self.model_name = model_name
        self._model = None

    @property
    def model(self):
        """Lazy load the reranking model"""
        if self._model is None:
            print(f"Loading reranker model: {self.model_name}")
            self._model = CrossEncoder(self.model_name)
        return self._model

    def rerank(self, query: str, documents: List[Dict[str, Any]],
               top_k: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Rerank documents based on relevance to query

        Args:
            query: Search query string
            documents: List of document dictionaries with content
            top_k: Return only top-k results (None for all)

        Returns:
            Reranked documents with reranker scores
        """
        if not documents:
            return []

        # Prepare query-document pairs for cross-encoder
        query_doc_pairs = []
        for doc in documents:
            content = doc.get('content', '')
            # Truncate content if too long (cross-encoders have token limits)
            truncated_content = self._truncate_content(content)
            query_doc_pairs.append([query, truncated_content])

        # Get reranker scores
        try:
            scores = self.model.predict(query_doc_pairs)
        except Exception as e:
            print(f"Reranker prediction failed: {e}")
            # Return original documents with zero reranker scores
            for doc in documents:
                doc['reranker_score'] = 0.0
            return documents[:top_k] if top_k else documents

        # Add scores to documents
        for doc, score in zip(documents, scores):
            doc['reranker_score'] = float(score)
            doc['reranker_model'] = self.model_name

        # Sort by reranker score (descending)
        reranked_docs = sorted(documents, key=lambda x: x['reranker_score'], reverse=True)

        return reranked_docs[:top_k] if top_k else reranked_docs

    def _truncate_content(self, content: str, max_length: int = 512) -> str:
        """
        Truncate content to fit within model token limits

        Args:
            content: Document content
            max_length: Maximum character length

        Returns:
            Truncated content
        """
        if len(content) <= max_length:
            return content

        # Try to truncate at word boundaries
        truncated = content[:max_length]

        # Find last complete word
        last_space = truncated.rfind(' ')
        if last_space > max_length * 0.8:  # Don't cut too much
            truncated = truncated[:last_space]

        return truncated + "..."

    def rerank_with_threshold(self, query: str, documents: List[Dict[str, Any]],
                             threshold: float = 0.0, top_k: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Rerank documents and filter by relevance threshold

        Args:
            query: Search query
            documents: Documents to rerank
            threshold: Minimum reranker score to include
            top_k: Maximum results to return

        Returns:
            Filtered and reranked documents
        """
        reranked = self.rerank(query, documents, top_k=None)
        filtered = [doc for doc in reranked if doc.get('reranker_score', 0) >= threshold]

        return filtered[:top_k] if top_k else filtered

    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the reranker model"""
        return {
            'model_name': self.model_name,
            'model_type': 'cross_encoder',
            'loaded': self._model is not None,
            'max_seq_length': getattr(self._model, 'max_seq_length', None) if self._model else None
        }


class HybridReranker:
    """
    Advanced reranker that combines multiple reranking strategies
    """

    def __init__(self, primary_model: str = "BAAI/bge-reranker-base",
                 secondary_model: str = None):
        """
        Initialize hybrid reranker

        Args:
            primary_model: Primary reranking model
            secondary_model: Secondary model for ensemble reranking
        """
        self.primary_reranker = BGEReranker(primary_model)
        self.secondary_reranker = BGEReranker(secondary_model) if secondary_model else None

    def rerank(self, query: str, documents: List[Dict[str, Any]],
               top_k: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Rerank using primary model, optionally with secondary model ensemble
        """
        # Primary reranking
        primary_reranked = self.primary_reranker.rerank(query, documents, top_k=None)

        if not self.secondary_reranker:
            return primary_reranked[:top_k] if top_k else primary_reranked

        # Ensemble reranking
        secondary_reranked = self.secondary_reranker.rerank(query, documents, top_k=None)

        # Combine scores (simple average for now)
        combined_docs = []
        for primary_doc, secondary_doc in zip(primary_reranked, secondary_reranked):
            combined_score = (primary_doc['reranker_score'] + secondary_doc['reranker_score']) / 2
            doc_copy = primary_doc.copy()
            doc_copy['reranker_score'] = combined_score
            doc_copy['reranker_ensemble'] = True
            combined_docs.append(doc_copy)

        # Re-sort by combined score
        combined_docs.sort(key=lambda x: x['reranker_score'], reverse=True)

        return combined_docs[:top_k] if top_k else combined_docs
