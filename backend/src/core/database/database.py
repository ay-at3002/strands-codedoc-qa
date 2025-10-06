"""
Database schema and models for Strands Agents CodeDoc QA
"""

import sqlite3
from pathlib import Path
import json
from typing import List, Optional, Dict, Any

# Optional import for sqlite-vss
try:
    import sqlite_vss
    SQLITE_VSS_AVAILABLE = True
except ImportError:
    SQLITE_VSS_AVAILABLE = False
    print("Warning: sqlite-vss not available. Vector search will use fallback methods.")

from ...config.settings import settings


class Database:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or settings.database_path
        self.init_database()

    def init_database(self):
        """Initialize the database with required tables"""
        with sqlite3.connect(self.db_path) as conn:
            # Enable FTS5 and VSS extensions (if available)
            if SQLITE_VSS_AVAILABLE:
                conn.enable_load_extension(True)
                sqlite_vss.load(conn)

            # Create repositories table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS repositories (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    path TEXT NOT NULL,
                    status TEXT DEFAULT 'indexing',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create chunks table with enhanced metadata for hybrid chunking
            conn.execute("""
                CREATE TABLE IF NOT EXISTS chunks (
                    id TEXT PRIMARY KEY,
                    repository_id TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    start_line INTEGER NOT NULL,
                    end_line INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    chunk_type TEXT NOT NULL,  -- 'function', 'class', 'method', 'logic', etc.
                    language TEXT,  -- programming language for code chunks
                    name TEXT,  -- function/class name (for AST chunks)
                    parent_context TEXT,  -- containing class/function (for methods)
                    chunking_method TEXT DEFAULT 'fallback',  -- 'tree_sitter', 'ai', 'fallback'
                    confidence TEXT DEFAULT 'medium',  -- 'high', 'medium', 'low'
                    metadata TEXT,  -- JSON string with additional metadata
                    FOREIGN KEY (repository_id) REFERENCES repositories (id)
                )
            """)

            # Add new columns to existing tables if they don't exist
            # This allows for database migration
            try:
                conn.execute("ALTER TABLE chunks ADD COLUMN name TEXT")
            except sqlite3.OperationalError:
                pass  # Column already exists

            try:
                conn.execute("ALTER TABLE chunks ADD COLUMN parent_context TEXT")
            except sqlite3.OperationalError:
                pass

            try:
                conn.execute("ALTER TABLE chunks ADD COLUMN chunking_method TEXT DEFAULT 'fallback'")
            except sqlite3.OperationalError:
                pass

            try:
                conn.execute("ALTER TABLE chunks ADD COLUMN confidence TEXT DEFAULT 'medium'")
            except sqlite3.OperationalError:
                pass

            try:
                conn.execute("ALTER TABLE chunks ADD COLUMN metadata TEXT")
            except sqlite3.OperationalError:
                pass

            # Create FTS5 virtual table for full-text search
            conn.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                    content,
                    file_path,
                    chunk_type,
                    language,
                    content='chunks',
                    content_rowid='id'
                )
            """)

            # Create embeddings table for vector search
            conn.execute("""
                CREATE TABLE IF NOT EXISTS embeddings (
                    id TEXT PRIMARY KEY,
                    chunk_id TEXT NOT NULL,
                    vector BLOB NOT NULL,  -- 384-dimensional vector for bge-small-en-v1.5
                    model TEXT NOT NULL,
                    FOREIGN KEY (chunk_id) REFERENCES chunks (id)
                )
            """)

            # Create vector similarity search table (optional - requires sqlite-vss)
            try:
                conn.execute("""
                    CREATE VIRTUAL TABLE IF NOT EXISTS embeddings_vss
                    USING vss0(
                        vector(384)
                    )
                """)
            except sqlite3.OperationalError:
                print("Warning: sqlite-vss extension not available. Vector search will use fallback methods.")
                # Create a regular table for embeddings storage without VSS
                pass

            # Create commits table for commit/PR data
            conn.execute("""
                CREATE TABLE IF NOT EXISTS commits (
                    id TEXT PRIMARY KEY,
                    repository_id TEXT NOT NULL,
                    commit_hash TEXT NOT NULL,
                    message TEXT NOT NULL,
                    author TEXT,
                    date TIMESTAMP,
                    diff TEXT,  -- git diff content
                    FOREIGN KEY (repository_id) REFERENCES repositories (id)
                )
            """)

            # Create indexes for better performance
            conn.execute("CREATE INDEX IF NOT EXISTS idx_chunks_repo ON chunks(repository_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_chunks_file ON chunks(file_path)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_embeddings_chunk ON embeddings(chunk_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_commits_repo ON commits(repository_id)")

    def add_repository(self, repo_id: str, name: str, path: str) -> bool:
        """Add a repository to the database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO repositories (id, name, path, status, updated_at)
                    VALUES (?, ?, ?, 'indexing', CURRENT_TIMESTAMP)
                """, (repo_id, name, path))
                return True
        except Exception as e:
            print(f"Error adding repository: {e}")
            return False

    def update_repository_status(self, repo_id: str, status: str) -> bool:
        """Update repository status"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    UPDATE repositories
                    SET status = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (status, repo_id))
                return True
        except Exception as e:
            print(f"Error updating repository status: {e}")
            return False

    def add_chunk(self, chunk_id: str, repository_id: str, file_path: str,
                  start_line: int, end_line: int, content: str,
                  chunk_type: str, language: str = None, name: str = None,
                  parent_context: str = None, chunking_method: str = 'fallback',
                  confidence: str = 'medium', metadata: dict = None) -> bool:
        """Add a chunk to the database with enhanced metadata"""
        try:
            import json
            metadata_json = json.dumps(metadata) if metadata else None

            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO chunks (id, repository_id, file_path, start_line, end_line,
                                      content, chunk_type, language, name, parent_context,
                                      chunking_method, confidence, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (chunk_id, repository_id, file_path, start_line, end_line,
                      content, chunk_type, language, name, parent_context,
                      chunking_method, confidence, metadata_json))

                # FTS table automatically syncs with chunks table via content='chunks' configuration

                return True
        except Exception as e:
            print(f"Error adding chunk: {e}")
            return False

    def add_embedding(self, chunk_id: str, vector: bytes, model: str) -> bool:
        """Add embedding vector for a chunk"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO embeddings (id, chunk_id, vector, model)
                    VALUES (?, ?, ?, ?)
                """, (f"{chunk_id}_{model}", chunk_id, vector, model))

                # Also update VSS table (this is a simplified approach)
                # In practice, you might want to sync this differently
                return True
        except Exception as e:
            print(f"Error adding embedding: {e}")
            return False

    def search_text(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search chunks using FTS5"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("""
                    SELECT c.*, rank
                    FROM chunks_fts fts
                    JOIN chunks c ON c.id = fts.rowid
                    WHERE chunks_fts MATCH ?
                    ORDER BY rank
                    LIMIT ?
                """, (query, limit))

                results = []
                for row in cursor.fetchall():
                    results.append({
                        'id': row['id'],
                        'content': row['content'],
                        'file_path': row['file_path'],
                        'start_line': row['start_line'],
                        'end_line': row['end_line'],
                        'chunk_type': row['chunk_type'],
                        'language': row['language'],
                        'rank': row['rank']
                    })

                return results
        except Exception as e:
            print(f"Error in text search: {e}")
            return []

    def search_similar(self, query_vector: bytes, limit: int = 10) -> List[Dict[str, Any]]:
        """Search similar chunks using vector similarity (with VSS fallback)"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Try VSS first (if available)
                if SQLITE_VSS_AVAILABLE:
                    try:
                        conn.enable_load_extension(True)
                        sqlite_vss.load(conn)

                        # Use VSS for vector search
                        cursor = conn.execute("""
                            SELECT c.*, distance
                            FROM embeddings_vss
                            JOIN embeddings e ON e.chunk_id = embeddings_vss.chunk_id
                            JOIN chunks c ON c.id = e.chunk_id
                            WHERE vss_search(vector, ?)
                            LIMIT ?
                        """, (query_vector, limit))

                        results = []
                        for row in cursor.fetchall():
                            results.append({
                                'id': row['id'],
                                'content': row['content'],
                                'file_path': row['file_path'],
                                'start_line': row['start_line'],
                                'end_line': row['end_line'],
                                'chunk_type': row['chunk_type'],
                                'distance': row['distance'] or 0.0
                            })

                        return results

                    except (sqlite3.OperationalError, AttributeError):
                        # VSS not available or failed, fall through to manual similarity
                        pass

                # Fallback: Manual vector similarity search
                return self._manual_vector_search(conn, query_vector, limit)

        except Exception as e:
            print(f"Error in similarity search: {e}")
            return []

    def _manual_vector_search(self, conn, query_vector: bytes, limit: int) -> List[Dict[str, Any]]:
        """Manual vector similarity search when VSS is not available"""
        try:
            # Convert query vector back to numpy array
            import numpy as np
            query_vec = np.frombuffer(query_vector, dtype=np.float32)

            # Get all embeddings and compute similarities (not scalable for production)
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT c.id, c.content, c.file_path, c.start_line, c.end_line,
                       c.chunk_type, c.language, c.name, c.repository_id,
                       e.vector
                FROM chunks c
                JOIN embeddings e ON c.id = e.chunk_id
                LIMIT 1000  -- Limit for performance, adjust as needed
            """)

            similarities = []
            for row in cursor.fetchall():
                chunk_vec = np.frombuffer(row['vector'], dtype=np.float32)

                # Cosine similarity
                dot_product = np.dot(query_vec, chunk_vec)
                norm1 = np.linalg.norm(query_vec)
                norm2 = np.linalg.norm(chunk_vec)

                if norm1 == 0 or norm2 == 0:
                    similarity = 0.0
                else:
                    similarity = dot_product / (norm1 * norm2)

                similarities.append({
                    'id': row['id'],
                    'content': row['content'],
                    'file_path': row['file_path'],
                    'start_line': row['start_line'],
                    'end_line': row['end_line'],
                    'chunk_type': row['chunk_type'],
                    'language': row['language'],
                    'name': row['name'],
                    'repository_id': row['repository_id'],
                    'similarity': similarity
                })

            # Sort by similarity and return top results
            similarities.sort(key=lambda x: x['similarity'], reverse=True)
            return similarities[:limit]

        except Exception as e:
            print(f"Error in manual vector search: {e}")
            return []

    def get_repositories(self) -> List[Dict[str, Any]]:
        """Get all repositories"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("""
                    SELECT id, name, path, status, created_at, updated_at
                    FROM repositories
                    ORDER BY updated_at DESC
                """)

                results = []
                for row in cursor.fetchall():
                    results.append({
                        'id': row['id'],
                        'name': row['name'],
                        'path': row['path'],
                        'status': row['status'],
                        'created_at': row['created_at'],
                        'updated_at': row['updated_at']
                    })

                return results
        except Exception as e:
            print(f"Error getting repositories: {e}")
            return []

    def get_repository_chunks(self, repository_id: str) -> List[Dict[str, Any]]:
        """Get all chunks for a repository"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("""
                    SELECT * FROM chunks
                    WHERE repository_id = ?
                    ORDER BY file_path, start_line
                """, (repository_id,))

                results = []
                for row in cursor.fetchall():
                    results.append({
                        'id': row['id'],
                        'content': row['content'],
                        'file_path': row['file_path'],
                        'start_line': row['start_line'],
                        'end_line': row['end_line'],
                        'chunk_type': row['chunk_type'],
                        'language': row['language']
                    })

                return results
        except Exception as e:
            print(f"Error getting repository chunks: {e}")
            return []

# Global database instance
db = Database()
