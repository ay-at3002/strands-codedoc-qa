"""
BM25 lexical search implementation using SQLite FTS5
Provides precise lexical matching for code and documentation search
"""

import sqlite3
import math
from typing import List, Dict, Any, Optional, Tuple
from ..database import db


class BM25Search:
    """
    BM25 search implementation using SQLite FTS5
    Calculates relevance scores based on term frequency and document frequency
    """

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        """
        Initialize BM25 with standard parameters

        Args:
            k1: Term frequency saturation parameter (typically 1.2-2.0)
            b: Length normalization parameter (typically 0.75)
        """
        self.k1 = k1
        self.b = b
        self._avg_doc_len = None
        self._doc_count = None
        self._term_doc_freq = {}

    def search(self, query: str, repo_id: Optional[str] = None,
               limit: int = 50) -> List[Dict[str, Any]]:
        """
        Perform BM25 search for the given query

        Args:
            query: Search query string
            repo_id: Optional repository filter
            limit: Maximum number of results to return

        Returns:
            List of chunks with BM25 scores and metadata
        """
        # Tokenize query (simple whitespace splitting for now)
        query_terms = self._tokenize_query(query)

        if not query_terms:
            return []

        # Get initial candidates using FTS5
        candidates = self._get_fts_candidates(query_terms, repo_id, limit * 2)

        if not candidates:
            return []

        # Calculate BM25 scores
        scored_results = []
        for candidate in candidates:
            bm25_score = self._calculate_bm25_score(
                candidate['content'], query_terms, candidate['doc_length']
            )

            if bm25_score > 0:
                candidate['bm25_score'] = bm25_score
                candidate['search_method'] = 'bm25'
                scored_results.append(candidate)

        # Sort by BM25 score and return top results
        scored_results.sort(key=lambda x: x['bm25_score'], reverse=True)
        return scored_results[:limit]

    def _tokenize_query(self, query: str) -> List[str]:
        """Simple query tokenization"""
        # Remove common punctuation and split
        import re
        query = re.sub(r'[^\w\s]', ' ', query.lower())
        return [term for term in query.split() if len(term) > 1]

    def _get_fts_candidates(self, query_terms: List[str], repo_id: Optional[str],
                           limit: int) -> List[Dict[str, Any]]:
        """Get candidate documents using FTS5"""
        # Build FTS query
        fts_query = ' OR '.join(f'"{term}"' for term in query_terms)

        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()

            # Get chunks with FTS matching
            repo_filter = f"AND repository_id = '{repo_id}'" if repo_id else ""

            # Use simple FTS ranking for now (can be enhanced with proper BM25 later)
            query = f"""
                SELECT c.id, c.content, c.file_path, c.start_line, c.end_line,
                       c.chunk_type, c.language, c.name, c.repository_id,
                       LENGTH(c.content) as doc_length
                FROM chunks c
                JOIN chunks_fts fts ON c.id = fts.rowid
                WHERE chunks_fts MATCH ?
                {repo_filter}
                ORDER BY rank
                LIMIT ?
            """

            try:
                cursor.execute(query, (fts_query, limit))
            except sqlite3.OperationalError:
                # Fallback if bm25 function not available
                cursor.execute(f"""
                    SELECT c.id, c.content, c.file_path, c.start_line, c.end_line,
                           c.chunk_type, c.language, c.name, c.repository_id,
                           LENGTH(c.content) as doc_length
                    FROM chunks c
                    JOIN chunks_fts fts ON c.id = fts.rowid
                    WHERE chunks_fts MATCH ?
                    {repo_filter}
                    ORDER BY rank
                    LIMIT ?
                """, (fts_query, limit))

            results = []
            for row in cursor.fetchall():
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
                    'doc_length': row[9]
                })

            return results

    def _calculate_bm25_score(self, document: str, query_terms: List[str],
                             doc_length: int) -> float:
        """
        Calculate BM25 score for a document given query terms

        BM25 formula: Σ IDF(qi) * (TF(qi,D) * (k1 + 1)) / (TF(qi,D) + k1 * (1 - b + b * (doc_len / avg_doc_len)))
        """
        if not self._avg_doc_len or not self._doc_count:
            self._load_collection_stats()

        if self._avg_doc_len == 0:
            return 0.0

        score = 0.0
        doc_terms = self._tokenize_query(document)

        for term in query_terms:
            if term not in doc_terms:
                continue

            # Term frequency in document
            tf = doc_terms.count(term)

            # Document frequency (simplified - using collection stats)
            df = self._get_document_frequency(term)

            if df == 0:
                continue

            # IDF calculation
            idf = math.log((self._doc_count - df + 0.5) / (df + 0.5))

            # BM25 TF component
            tf_component = (tf * (self.k1 + 1)) / (tf + self.k1 * (1 - self.b + self.b * (doc_length / self._avg_doc_len)))

            score += idf * tf_component

        return score

    def _load_collection_stats(self):
        """Load collection statistics for BM25 scoring"""
        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()

            # Get document count
            cursor.execute("SELECT COUNT(*) FROM chunks")
            self._doc_count = cursor.fetchone()[0]

            # Get average document length
            cursor.execute("SELECT AVG(LENGTH(content)) FROM chunks")
            result = cursor.fetchone()
            self._avg_doc_len = result[0] if result[0] else 100  # fallback

    def _get_document_frequency(self, term: str) -> int:
        """Get document frequency for a term (simplified)"""
        # For now, use a simple heuristic based on term length and commonality
        # In a full implementation, this would query the FTS index for df
        common_terms = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}

        if term in common_terms:
            return max(1, int(self._doc_count * 0.8))  # Very common
        elif len(term) <= 3:
            return max(1, int(self._doc_count * 0.6))  # Short terms are common
        else:
            return max(1, int(self._doc_count * 0.1))  # Less common terms

    def get_search_stats(self) -> Dict[str, Any]:
        """Get search statistics for monitoring"""
        self._load_collection_stats()
        return {
            'total_documents': self._doc_count,
            'avg_document_length': self._avg_doc_len,
            'bm25_k1': self.k1,
            'bm25_b': self.b
        }
