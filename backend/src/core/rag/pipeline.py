"""
RAG Pipeline for CodeDoc QA using Strands Agents
Handles embeddings generation, vector search, and citation support
"""

import os
import hashlib
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path

# Strands Agents
from strands import Agent, tool
from strands_tools import file_read

# ML libraries
from sentence_transformers import SentenceTransformer
import numpy as np

# Local imports
from ..database import db
from ...tools.git import git_ingestor
from ...models.providers import create_agent_with_fallback
from ...config.settings import settings
from ..parsing import TreeSitterParser, MarkdownChunker
from ..search import HybridSearch

class RAGPipeline:
    def __init__(self):
        # Initialize sentence transformer for embeddings
        self.embedding_model = SentenceTransformer(settings.embedding_model)

        # Initialize Strands Agents for RAG tasks with proper naming and model providers
        self.chunking_agent = create_agent_with_fallback(
            name="code_chunking_agent",
            system_prompt="""You are an expert at analyzing code and breaking it into meaningful chunks.
            You understand programming languages, identify functions, classes, and logical units.""",
            tools=[file_read]
        )

        self.retrieval_agent = create_agent_with_fallback(
            name="code_retrieval_agent",
            system_prompt="""You are an expert at finding relevant code snippets and documentation.
            You can search through codebases and identify the most relevant information for user queries.""",
            tools=[file_read]
        )

        self.citation_agent = create_agent_with_fallback(
            name="citation_generator_agent",
            system_prompt="""You are an expert at creating citations and references.
            You can identify specific code locations and create accurate citations.""",
            tools=[file_read]
        )

        # Initialize tree-sitter parser for precise AST-based chunking
        self.tree_sitter_parser = TreeSitterParser()

        # Initialize markdown chunker for document structure-aware chunking
        self.markdown_chunker = MarkdownChunker()

        # Initialize hybrid search for optimal retrieval
        self.hybrid_search = HybridSearch(
            bm25_weight=0.4,
            knn_weight=0.6,
            enable_reranking=True
        )

    def process_repository(self, repo_path: str, repo_id: str) -> Dict[str, Any]:
        """Process a repository using Strands Agents for intelligent chunking"""
        try:
            # Discover files
            files = git_ingestor.discover_files(repo_path)

            total_chunks = 0
            processed_files = 0

            for file_info in files[:50]:  # Limit for demo
                try:
                    chunks = self._process_file_with_agent(file_info, repo_id)
                    total_chunks += len(chunks)
                    processed_files += 1
                except Exception as e:
                    print(f"Error processing {file_info['path']}: {e}")
                    continue

            return {
                "status": "completed",
                "files_processed": processed_files,
                "chunks_created": total_chunks,
                "repository_id": repo_id
            }

        except Exception as e:
            return {
                "status": "failed",
                "error": str(e),
                "repository_id": repo_id
            }

    def _process_file_with_agent(self, file_info: Dict, repo_id: str) -> List[Dict]:
        """
        Hybrid chunking: Use both tree-sitter AST parsing and AI chunking
        Combines precision of AST parsing with intelligence of AI analysis
        """
        file_path = file_info['absolute_path']

        try:
            # Read file content
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            if not content.strip():
                return []

            all_chunks = []

            # Choose chunking strategy based on file type
            if self.markdown_chunker.is_markdown_file(file_info['absolute_path']):
                # Markdown files: Use heading-based chunking
                markdown_chunks = self._process_with_markdown_chunker(file_info, repo_id, content)
                all_chunks.extend(markdown_chunks)

                # Also try AI chunking for complementary sections
                ai_chunks = self._process_with_ai_chunking(file_info, repo_id, content)
                all_chunks.extend(ai_chunks)
            else:
                # Code files: Use tree-sitter + AI chunking
                # Method 1: Tree-sitter AST-based chunking (High precision)
                ast_chunks = self._process_with_tree_sitter(file_info, repo_id, content)
                all_chunks.extend(ast_chunks)

                # Method 2: AI-powered chunking (Intelligent segmentation)
                ai_chunks = self._process_with_ai_chunking(file_info, repo_id, content)
                all_chunks.extend(ai_chunks)

                # Method 3: Fallback line-based chunking (Coverage guarantee)
                if not all_chunks:
                    fallback_chunks = self._create_chunks_from_content(content, file_info, repo_id)
                    all_chunks.extend(fallback_chunks)

            # Remove duplicates and optimize
            unique_chunks = self._deduplicate_chunks(all_chunks)

            # Generate appropriate logging based on file type
            if self.markdown_chunker.is_markdown_file(file_path):
                markdown_chunks = [c for c in all_chunks if c.get('chunking_method') == 'markdown_headings']
                ai_chunks = [c for c in all_chunks if c.get('chunking_method') != 'markdown_headings']
                print(f"Processed markdown {file_path}: {len(markdown_chunks)} heading + {len(ai_chunks)} AI + {len(unique_chunks)} total chunks")
            else:
                ast_chunks = [c for c in all_chunks if c.get('chunking_method') == 'tree_sitter']
                ai_chunks = [c for c in all_chunks if c.get('chunking_method') != 'tree_sitter']
                print(f"Processed {file_path}: {len(ast_chunks)} AST + {len(ai_chunks)} AI + {len(unique_chunks)} total chunks")

            return unique_chunks

        except Exception as e:
            print(f"Error in hybrid chunking for {file_path}: {e}")
            # Ultimate fallback
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            return self._create_chunks_from_content(content, file_info, repo_id)

    def _process_with_tree_sitter(self, file_info: Dict, repo_id: str, content: str) -> List[Dict]:
        """Process file using tree-sitter AST parsing"""
        chunks = []

        try:
            ast_chunks = self.tree_sitter_parser.parse_file(file_info['absolute_path'])

            for chunk in ast_chunks:
                # Convert CodeChunk to dict format and store in database
                chunk_dict = {
                    'id': chunk.id,
                    'repository_id': repo_id,
                    'file_path': chunk.file_path,
                    'start_line': chunk.start_line,
                    'end_line': chunk.end_line,
                    'content': chunk.content,
                    'chunk_type': chunk.chunk_type,
                    'language': chunk.language,
                    'name': chunk.name,
                    'parent_context': chunk.parent_context,
                    'metadata': {
                        **chunk.metadata,
                        'chunking_method': 'tree_sitter',
                        'confidence': 'high'
                    }
                }

                # Store chunk in database
                success = db.add_chunk(
                    chunk_id=chunk.id,
                    repository_id=repo_id,
                    file_path=chunk.file_path,
                    start_line=chunk.start_line,
                    end_line=chunk.end_line,
                    content=chunk.content,
                    chunk_type=chunk.chunk_type,
                    language=chunk.language,
                    name=chunk.name,
                    parent_context=chunk.parent_context,
                    chunking_method='tree_sitter',
                    confidence='high',
                    metadata=chunk_dict['metadata']
                )

                if success:
                    # Generate and store embedding
                    embedding = self.embedding_model.encode(chunk.content).tolist()
                    embedding_bytes = np.array(embedding, dtype=np.float32).tobytes()
                    db.add_embedding(chunk.id, embedding_bytes, settings.embedding_model)

                    chunks.append(chunk_dict)

        except Exception as e:
            print(f"Tree-sitter parsing failed: {e}")

        return chunks

    def _process_with_markdown_chunker(self, file_info: Dict, repo_id: str, content: str) -> List[Dict]:
        """Process markdown file using heading-based chunking"""
        chunks = []

        try:
            markdown_chunks = self.markdown_chunker.chunk_document(file_info['absolute_path'])

            for chunk in markdown_chunks:
                # Convert MarkdownChunk to dict format expected by the rest of the pipeline
                chunk_dict = {
                    'id': chunk.id,
                    'repository_id': repo_id,
                    'file_path': chunk.file_path,
                    'start_line': chunk.start_line,
                    'end_line': chunk.end_line,
                    'content': chunk.content,
                    'chunk_type': chunk.chunk_type,
                    'language': 'markdown',
                    'name': chunk.heading_text,
                    'parent_context': chunk.parent_heading,
                    'metadata': {
                        'chunking_method': 'markdown_headings',
                        'confidence': 'high',
                        'heading_level': chunk.heading_level,
                        'document_structure': 'hierarchical'
                    }
                }

                # Store chunk in database
                success = db.add_chunk(
                    chunk_id=chunk.id,
                    repository_id=repo_id,
                    file_path=chunk.file_path,
                    start_line=chunk.start_line,
                    end_line=chunk.end_line,
                    content=chunk.content,
                    chunk_type=chunk.chunk_type,
                    language='markdown',
                    name=chunk.heading_text,
                    parent_context=chunk.parent_heading,
                    chunking_method='markdown_headings',
                    confidence='high',
                    metadata=chunk_dict['metadata']
                )

                if success:
                    # Generate and store embedding
                    embedding = self.embedding_model.encode(chunk.content).tolist()
                    embedding_bytes = np.array(embedding, dtype=np.float32).tobytes()
                    db.add_embedding(chunk.id, embedding_bytes, settings.embedding_model)

                    chunks.append(chunk_dict)

        except Exception as e:
            print(f"Markdown chunking failed: {e}")

        return chunks

    def _process_with_ai_chunking(self, file_info: Dict, repo_id: str, content: str) -> List[Dict]:
        """Process file using AI-powered chunking"""
        import json
        chunks = []
        try:
            # Use chunking agent to analyze and chunk the file
            analysis_prompt = f"""
            Analyze this code file and break it into meaningful chunks.
            Focus on logical code sections that complement AST-based parsing.

            File: {file_info['path']}
            Language: {file_info['extension']}

            Content:
            {content[:4000]}...

            Identify sections that AST parsing might miss, such as:
            - Multi-line comments and documentation blocks
            - Configuration sections or data structures
            - Groups of related import statements
            - Complex business logic that isn't a single function

            Return a JSON array of objects, where each object represents a chunk and has the following keys:
            - "start_line": The starting line number of the chunk.
            - "end_line": The ending line number of the chunk.
            - "chunk_type": A descriptive type for the chunk (e.g., 'comment_block', 'configuration', 'business_logic').
            - "name": A short, descriptive name for the chunk.

            Example response:
            [
              {{
                "start_line": 10,
                "end_line": 25,
                "chunk_type": "business_logic",
                "name": "Process user payment"
              }}
            ]
            """

            # Get agent analysis
            analysis_result = self.chunking_agent(analysis_prompt)

            # In a full implementation, we'd parse the agent's response
            # For now, let's assume the agent returns a JSON string
            try:
                ai_chunks = json.loads(str(analysis_result))
            except json.JSONDecodeError:
                print(f"AI chunking for {file_info['path']} returned invalid JSON: {analysis_result}")
                return []

            lines = content.split('\n')
            for ai_chunk in ai_chunks:
                start_line = ai_chunk.get('start_line')
                end_line = ai_chunk.get('end_line')
                chunk_type = ai_chunk.get('chunk_type', 'ai_chunk')
                name = ai_chunk.get('name', 'AI-generated chunk')

                if start_line is not None and end_line is not None:
                    chunk_content = '\n'.join(lines[start_line - 1:end_line])
                    chunk_id = hashlib.sha256(f"{repo_id}:{file_info['path']}:{start_line}:{end_line}".encode()).hexdigest()[:16]

                    chunk_dict = {
                        'id': chunk_id,
                        'repository_id': repo_id,
                        'file_path': file_info['path'],
                        'start_line': start_line,
                        'end_line': end_line,
                        'content': chunk_content,
                        'chunk_type': chunk_type,
                        'language': file_info['extension'].lstrip('.'),
                        'name': name,
                        'parent_context': None,
                        'metadata': {
                            'chunking_method': 'ai',
                            'confidence': 'medium'
                        }
                    }

                    # Store chunk in database
                    success = db.add_chunk(
                        chunk_id=chunk_id,
                        repository_id=repo_id,
                        file_path=file_info['path'],
                        start_line=start_line,
                        end_line=end_line,
                        content=chunk_content,
                        chunk_type=chunk_type,
                        language=file_info['extension'].lstrip('.'),
                        name=name,
                        parent_context=None,
                        chunking_method='ai',
                        confidence='medium',
                        metadata=chunk_dict['metadata']
                    )

                    if success:
                        # Generate and store embedding
                        embedding = self.embedding_model.encode(chunk_content).tolist()
                        embedding_bytes = np.array(embedding, dtype=np.float32).tobytes()
                        db.add_embedding(chunk_id, embedding_bytes, settings.embedding_model)
                        chunks.append(chunk_dict)

            return chunks

        except Exception as e:
            print(f"AI chunking failed for {file_info['path']}: {e}")
            return []

    def _deduplicate_chunks(self, chunks: List[Dict]) -> List[Dict]:
        """Remove duplicate or overlapping chunks"""
        if not chunks:
            return chunks

        # Sort by start line
        sorted_chunks = sorted(chunks, key=lambda x: x['start_line'])

        deduplicated = []
        for chunk in sorted_chunks:
            # Check for significant overlap with last added chunk
            if deduplicated:
                last_chunk = deduplicated[-1]
                # If chunks overlap by more than 50%, skip this one
                overlap_start = max(chunk['start_line'], last_chunk['start_line'])
                overlap_end = min(chunk['end_line'], last_chunk['end_line'])
                overlap_lines = max(0, overlap_end - overlap_start)

                chunk_lines = chunk['end_line'] - chunk['start_line']
                last_lines = last_chunk['end_line'] - last_chunk['start_line']

                if overlap_lines > min(chunk_lines, last_lines) * 0.5:
                    continue

            deduplicated.append(chunk)

        return deduplicated

    def _create_chunks_from_content(self, content: str, file_info: Dict, repo_id: str) -> List[Dict]:
        """Create chunks from file content with embeddings"""
        chunks = []
        lines = content.split('\n')

        # Simple chunking strategy: split by functions/classes or fixed size
        chunk_size = 50  # lines per chunk
        overlap = 10     # lines of overlap

        for i in range(0, len(lines), chunk_size - overlap):
            end_idx = min(i + chunk_size, len(lines))
            chunk_lines = lines[i:end_idx]
            chunk_content = '\n'.join(chunk_lines)

            if not chunk_content.strip():
                continue

            # Generate embedding
            embedding = self.embedding_model.encode(chunk_content).tolist()

            # Create chunk record
            chunk_id = hashlib.sha256(f"{repo_id}:{file_info['path']}:{i}".encode()).hexdigest()[:16]

            chunk = {
                'id': chunk_id,
                'repository_id': repo_id,
                'file_path': file_info['path'],
                'start_line': i + 1,
                'end_line': end_idx,
                'content': chunk_content,
                'chunk_type': 'code',
                'language': file_info['extension'].lstrip('.'),
                'embedding': embedding
            }

            # Store in database
            db.add_chunk(
                chunk_id=chunk_id,
                repository_id=repo_id,
                file_path=file_info['path'],
                start_line=i + 1,
                end_line=end_idx,
                content=chunk_content,
                chunk_type='code',
                language=file_info['extension'].lstrip('.')
            )

            # Store embedding
            embedding_bytes = np.array(embedding, dtype=np.float32).tobytes()
            db.add_embedding(chunk_id, embedding_bytes, 'sentence-transformers/all-MiniLM-L6-v2')

            chunks.append(chunk)

        return chunks

    async def query_repository_stream(self, query: str, repo_id: Optional[str] = None, top_k: int = 5):
        """Query repository using hybrid RAG with Strands Agents, streaming results."""
        import asyncio
        # Step 1: Hybrid search
        try:
            relevant_chunks = self.hybrid_search.search(query=query, repo_id=repo_id, limit=top_k)
            if not relevant_chunks:
                yield {"answer": "No relevant information found.", "citations": [], "metadata": {"status": "completed"}}
                return
            yield {"citations": self._extract_citations_from_response("", relevant_chunks), "metadata": {"status": "retrieving"}}
        except Exception as e:
            yield {"answer": f"Search failed: {e}", "citations": [], "metadata": {"status": "error"}}
            return

        # Step 2: Use retrieval agent
        context_prompt = f"User query: {query}\n\nRelevant code chunks:\n{self._format_chunks_for_agent(relevant_chunks)}\n\nPlease analyze these code chunks and provide a comprehensive answer."

        # This part needs to be truly async if the agent library supports it.
        # For now, we simulate async behavior.
        analysis_result = await asyncio.to_thread(self.retrieval_agent, context_prompt)

        # Step 3: Generate citations
        citation_prompt = f"Based on this analysis: {analysis_result}\n\nAnd these source chunks: {self._format_chunks_for_agent(relevant_chunks)}\n\nCreate accurate citations."
        citations_result = await asyncio.to_thread(self.citation_agent, citation_prompt)
        citations = self._extract_citations_from_response(str(citations_result), relevant_chunks)

        yield {
            "answer": str(analysis_result),
            "citations": citations,
            "metadata": {"status": "completed"}
        }

    def query_repository(self, query: str, repo_id: Optional[str] = None, top_k: int = 5) -> Dict[str, Any]:
        """Non-streaming version for compatibility."""
        import asyncio
        final_result = {}
        async def run_stream():
            nonlocal final_result
            async for result in self.query_repository_stream(query, repo_id, top_k):
                final_result.update(result)

        asyncio.run(run_stream())
        return final_result

    def _vector_search(self, query_embedding: np.ndarray, repo_id: Optional[str], top_k: int, query: str = None) -> List[Dict]:
        """Perform vector similarity search"""
        # Convert to bytes for database search
        query_bytes = query_embedding.astype(np.float32).tobytes()

        # Search database (simplified - in practice you'd use proper VSS)
        # For now, we'll use text search as fallback
        if repo_id:
            chunks = db.get_repository_chunks(repo_id)
        else:
            # This is simplified - you'd need to implement cross-repo search
            chunks = []

        # Calculate cosine similarity (simplified)
        results = []
        for chunk in chunks[:50]:  # Limit for performance
            # In practice, you'd retrieve stored embeddings and calculate similarity
            # For now, using basic text matching if query is provided
            if query and any(word.lower() in chunk['content'].lower() for word in query.lower().split()):
                results.append({
                    **chunk,
                    'similarity_score': 0.5  # Placeholder
                })

        return results[:top_k]

    def _format_chunks_for_agent(self, chunks: List[Dict]) -> str:
        """Format chunks for agent consumption"""
        formatted = []
        for i, chunk in enumerate(chunks, 1):
            formatted.append(f"""
            Chunk {i}:
            File: {chunk['file_path']}
            Lines: {chunk['start_line']}-{chunk['end_line']}
            Content:
            {chunk['content'][:500]}...
            """)
        return '\n'.join(formatted)

    def _extract_citations_from_response(self, response: str, chunks: List[Dict]) -> List[Dict]:
        """Extract citations from agent response"""
        citations = []
        for chunk in chunks:
            citations.append({
                "file_path": chunk['file_path'],
                "start_line": chunk['start_line'],
                "end_line": chunk['end_line'],
                "content_preview": chunk['content'][:100] + "...",
                "relevance_score": 0.8  # Placeholder
            })
        return citations

# Global RAG pipeline instance
rag_pipeline = RAGPipeline()
