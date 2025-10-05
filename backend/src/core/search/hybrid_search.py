"""
Hybrid search combining BM25 lexical search with kNN semantic search
Provides optimal retrieval by leveraging both lexical precision and semantic understanding
"""

import sqlite3
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from sklearn.metrics.pairwise import cosine_similarity

from .bm25_search import BM25Search
from .reranker import BGEReranker
from ..database import db
from ...config.settings import settings


class HybridSearch:
    """
    Hybrid search combining BM25 and kNN for optimal code documentation retrieval

    Search strategy:
    1. Use BM25 for lexical matching (precision for exact terms)
    2. Use kNN for semantic matching (understanding for concepts)
    3. Combine scores with configurable weights
    4. Apply optional reranking for final quality
    """

    def __init__(self, bm25_weight: float = 0.4, knn_weight: float = 0.6,
                 enable_reranking: bool = True, reranker_model: str = "BAAI/bge-reranker-base"):
        """
        Initialize hybrid search

        Args:
            bm25_weight: Weight for BM25 lexical scores (0.0-1.0)
            knn_weight: Weight for kNN semantic scores (0.0-1.0)
            enable_reranking: Whether to use reranking for result quality
            reranker_model: Model to use for reranking
        """
        self.bm25_weight = bm25_weight
        self.knn_weight = knn_weight
        self.enable_reranking = enable_reranking
        self.bm25_search = BM25Search()
        self.reranker = BGEReranker(reranker_model) if enable_reranking else None

        # Lazy load embedding model
        self._embedding_model = None

    @property
    def embedding_model(self):
        """Lazy load embedding model"""
        if self._embedding_model is None:
            from sentence_transformers import SentenceTransformer
            self._embedding_model = SentenceTransformer(settings.embedding_model)
        return self._embedding_model

    def search(self, query: str, repo_id: Optional[str] = None,
               limit: int = 20, min_score: float = 0.0) -> List[Dict[str, Any]]:
        """
        Perform hybrid search combining BM25 and kNN

        Args:
            query: Search query
            repo_id: Optional repository filter
            limit: Maximum results to return
            min_score: Minimum combined score threshold

        Returns:
            Ranked list of chunks with combined scores
        """
        # Get BM25 results
        bm25_results = self.bm25_search.search(query, repo_id, limit * 2)

        # Get kNN results
        knn_results = self._knn_search(query, repo_id, limit * 2)

        # Combine results
        combined_results = self._combine_results(bm25_results, knn_results, limit)

        # Filter by minimum score
        filtered_results = [r for r in combined_results if r.get('combined_score', 0) >= min_score]

        return filtered_results[:limit]

    def _knn_search(self, query: str, repo_id: Optional[str] = None,
                   limit: int = 50) -> List[Dict[str, Any]]:
        """Perform kNN semantic search using vector embeddings"""
        # Generate query embedding
        query_embedding = self.embedding_model.encode([query])[0]

        # Search for similar embeddings in database
        candidates = self._vector_search(query_embedding, repo_id, limit)

        # Calculate cosine similarities
        results = []
        for candidate in candidates:
            similarity = self._cosine_similarity(query_embedding, candidate['embedding'])
            candidate['knn_score'] = similarity
            candidate['search_method'] = 'knn'
            results.append(candidate)

        return results

    def _vector_search(self, query_embedding: np.ndarray, repo_id: Optional[str],
                      limit: int) -> List[Dict[str, Any]]:
        """Search for similar vectors in the database"""
        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()

            # Try vector search first (sqlite-vss if available)
            try:
                # Convert embedding to bytes for VSS search
                embedding_bytes = query_embedding.astype(np.float32).tobytes()

                repo_filter = f"AND c.repository_id = '{repo_id}'" if repo_id else ""

                cursor.execute(f"""
                    SELECT c.id, c.content, c.file_path, c.start_line, c.end_line,
                           c.chunk_type, c.language, c.name, c.repository_id,
                           vss.vector as embedding_bytes
                    FROM chunks c
                    JOIN embeddings e ON c.id = e.chunk_id
                    JOIN embeddings_vss vss ON e.id = vss.rowid
                    WHERE vss.vector MATCH ? {repo_filter}
                    LIMIT ?
                """, (embedding_bytes, limit))

                results = []
                for row in cursor.fetchall():
                    # Convert bytes back to numpy array
                    embedding = np.frombuffer(row[9], dtype=np.float32)
                    results.append({
                        'id': row[0],
                        'content': row[1],
                        'file_path': row[2],
                        'start_line': row[3],
                        'end_line': row[4],
                        'chunk_type': row[5],
                        'language': row[6],
                        'name': row[7],
                        'repository_id': row[8],
                        'embedding': embedding
                    })

                if results:
                    return results

            except (sqlite3.OperationalError, AttributeError):
                # Fallback to cosine similarity with stored embeddings
                pass

            # Fallback: Load all embeddings and compute similarities (not scalable for production)
            repo_filter = f"AND c.repository_id = '{repo_id}'" if repo_id else ""

            cursor.execute(f"""
                SELECT c.id, c.content, c.file_path, c.start_line, c.end_line,
                       c.chunk_type, c.language, c.name, c.repository_id,
                       e.vector
                FROM chunks c
                JOIN embeddings e ON c.id = e.chunk_id
                WHERE 1=1 {repo_filter}
                LIMIT ?
            """, (limit * 10,))  # Get more candidates for manual similarity calculation

            all_candidates = []
            for row in cursor.fetchall():
                embedding = np.frombuffer(row[9], dtype=np.float32)
                all_candidates.append({
                    'id': row[0],
                    'content': row[1],
                    'file_path': row[2],
                    'start_line': row[3],
                    'end_line': row[4],
                    'chunk_type': row[5],
                    'language': row[6],
                    'name': row[7],
                    'repository_id': row[8],
                    'embedding': embedding
                })

            # Calculate similarities and return top results
            similarities = []
            for candidate in all_candidates:
                similarity = self._cosine_similarity(query_embedding, candidate['embedding'])
                similarities.append((similarity, candidate))

            similarities.sort(key=lambda x: x[0], reverse=True)
            return [candidate for _, candidate in similarities[:limit]]

    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors"""
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / (norm1 * norm2)

    def _combine_results(self, bm25_results: List[Dict], knn_results: List[Dict],
                        limit: int) -> List[Dict]:
        """
        Combine BM25 and kNN results using weighted scoring

        Strategy:
        1. Create union of all unique results
        2. For each result, combine available scores
        3. Apply score normalization and weighting
        4. Sort by combined score
        """
        # Create result dictionary keyed by chunk ID
        result_dict = {}

        # Add BM25 results
        for result in bm25_results:
            chunk_id = result['id']
            if chunk_id not in result_dict:
                result_dict[chunk_id] = result.copy()
            result_dict[chunk_id]['bm25_score'] = result.get('bm25_score', 0)

        # Add kNN results
        for result in knn_results:
            chunk_id = result['id']
            if chunk_id not in result_dict:
                result_dict[chunk_id] = result.copy()
            result_dict[chunk_id]['knn_score'] = result.get('knn_score', 0)

        # Calculate combined scores
        combined_results = []
        for chunk_id, result in result_dict.items():
            bm25_score = result.get('bm25_score', 0)
            knn_score = result.get('knn_score', 0)

            # Normalize scores to 0-1 range (BM25 can be > 1, kNN is 0-1)
            bm25_normalized = min(bm25_score / 10.0, 1.0)  # Assume max BM25 of 10
            knn_normalized = knn_score  # Already 0-1

            # Weighted combination
            combined_score = (self.bm25_weight * bm25_normalized +
                            self.knn_weight * knn_normalized)

            result['combined_score'] = combined_score
            result['score_breakdown'] = {
                'bm25_raw': bm25_score,
                'bm25_normalized': bm25_normalized,
                'knn_score': knn_score,
                'bm25_weight': self.bm25_weight,
                'knn_weight': self.knn_weight
            }
            result['search_method'] = 'hybrid'

            combined_results.append(result)

        # Sort by combined score
        combined_results.sort(key=lambda x: x['combined_score'], reverse=True)

        # Apply reranking if enabled
        if self.enable_reranking and self.reranker and len(combined_results) > 1:
            combined_results = self._apply_reranking(query, combined_results, limit)

        return combined_results[:limit]

    def _apply_reranking(self, query: str, documents: List[Dict], top_k: int) -> List[Dict]:
        """Apply reranking to improve result quality"""
        try:
            # Use reranker to reorder results
            reranked = self.reranker.rerank(query, documents, top_k=top_k)

            # Update search method indicator
            for doc in reranked:
                doc['search_method'] = 'hybrid_reranked'

            return reranked

        except Exception as e:
            print(f"Reranking failed: {e}")
            # Return original results if reranking fails
            return documents

    def get_search_stats(self) -> Dict[str, Any]:
        """Get hybrid search statistics"""
        bm25_stats = self.bm25_search.get_search_stats()

        reranker_info = None
        if self.reranker:
            reranker_info = self.reranker.get_model_info()

        return {
            'bm25_stats': bm25_stats,
            'hybrid_weights': {
                'bm25_weight': self.bm25_weight,
                'knn_weight': self.knn_weight
            },
            'embedding_model': settings.embedding_model,
            'embedding_dimension': settings.embedding_dimension,
            'reranking_enabled': self.enable_reranking,
            'reranker_info': reranker_info
        }
