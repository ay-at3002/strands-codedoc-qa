"""
Markdown heading-based document chunker
Provides intelligent document segmentation based on markdown heading hierarchies
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path

try:
    import markdown
    MARKDOWN_AVAILABLE = True
except ImportError:
    MARKDOWN_AVAILABLE = False

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False


@dataclass
class MarkdownChunk:
    """Represents a structured markdown chunk"""
    id: str
    content: str
    file_path: str
    start_line: int
    end_line: int
    heading_level: int
    heading_text: str
    parent_heading: Optional[str] = None
    chunk_type: str = "markdown"
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class MarkdownChunker:
    """
    Intelligent markdown document chunker based on heading hierarchies

    Strategy:
    - Parse markdown structure using regex and optional HTML parsing
    - Create chunks at different heading levels
    - Preserve document hierarchy and context
    - Handle nested sections appropriately
    """

    def __init__(self, max_chunk_size: int = 2000, min_chunk_size: int = 100):
        """
        Initialize markdown chunker

        Args:
            max_chunk_size: Maximum characters per chunk
            min_chunk_size: Minimum characters per chunk
        """
        self.max_chunk_size = max_chunk_size
        self.min_chunk_size = min_chunk_size
        self._heading_pattern = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)

    def chunk_document(self, file_path: str) -> List[MarkdownChunk]:
        """
        Chunk a markdown document based on heading structure

        Args:
            file_path: Path to markdown file

        Returns:
            List of MarkdownChunk objects
        """
        file_path = Path(file_path)

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            if not content.strip():
                return []

            # Parse markdown structure
            sections = self._parse_markdown_sections(content)

            # Create chunks from sections
            chunks = []
            for section in sections:
                chunk = self._create_chunk_from_section(section, str(file_path))
                if chunk:
                    chunks.append(chunk)

            # Post-process chunks (merge small ones, split large ones)
            chunks = self._post_process_chunks(chunks)

            return chunks

        except Exception as e:
            print(f"Error chunking markdown file {file_path}: {e}")
            return []

    def _parse_markdown_sections(self, content: str) -> List[Dict[str, Any]]:
        """
        Parse markdown content into hierarchical sections

        Returns:
            List of section dictionaries with content and metadata
        """
        lines = content.split('\n')
        sections = []
        current_section = None
        heading_stack = []  # Stack to track heading hierarchy

        i = 0
        while i < len(lines):
            line = lines[i]

            # Check if this line is a heading
            heading_match = self._heading_pattern.match(line)
            if heading_match:
                # Finish previous section
                if current_section:
                    current_section['end_line'] = i
                    current_section['content'] = '\n'.join(lines[current_section['start_line']:i])
                    sections.append(current_section)

                # Start new section
                level = len(heading_match.group(1))
                title = heading_match.group(2).strip()

                # Determine parent heading from stack
                parent_heading = None
                if heading_stack:
                    # Find the most recent heading with lower level
                    for prev_level, prev_title in reversed(heading_stack):
                        if prev_level < level:
                            parent_heading = prev_title
                            break

                current_section = {
                    'start_line': i,
                    'heading_level': level,
                    'heading_text': title,
                    'parent_heading': parent_heading,
                    'content': '',
                    'end_line': len(lines)
                }

                # Update heading stack
                # Remove headings at same or higher level
                while heading_stack and heading_stack[-1][0] >= level:
                    heading_stack.pop()
                heading_stack.append((level, title))

            i += 1

        # Add final section
        if current_section:
            current_section['end_line'] = len(lines)
            current_section['content'] = '\n'.join(lines[current_section['start_line']:])
            sections.append(current_section)

        # If no headings found, treat whole document as one section
        if not sections:
            sections.append({
                'start_line': 0,
                'heading_level': 1,
                'heading_text': 'Document',
                'parent_heading': None,
                'content': content,
                'end_line': len(lines)
            })

        return sections

    def _create_chunk_from_section(self, section: Dict[str, Any], file_path: str) -> Optional[MarkdownChunk]:
        """Create a MarkdownChunk from a parsed section"""
        content = section['content'].strip()

        if not content or len(content) < self.min_chunk_size:
            return None

        # Generate unique ID
        import hashlib
        chunk_id = hashlib.sha256(
            f"{file_path}:{section['heading_text']}:{section['start_line']}:{section['end_line']}".encode()
        ).hexdigest()[:16]

        return MarkdownChunk(
            id=chunk_id,
            content=content,
            file_path=file_path,
            start_line=section['start_line'] + 1,  # Convert to 1-indexed
            end_line=section['end_line'],
            heading_level=section['heading_level'],
            heading_text=section['heading_text'],
            parent_heading=section.get('parent_heading'),
            metadata={
                'chunking_method': 'markdown_headings',
                'confidence': 'high',
                'document_structure': 'hierarchical'
            }
        )

    def _post_process_chunks(self, chunks: List[MarkdownChunk]) -> List[MarkdownChunk]:
        """
        Post-process chunks to optimize size and coherence

        Strategies:
        1. Merge very small chunks with siblings or parents
        2. Split very large chunks at logical boundaries
        3. Ensure hierarchical relationships are maintained
        """
        if not chunks:
            return chunks

        processed_chunks = []

        for chunk in chunks:
            if len(chunk.content) > self.max_chunk_size:
                # Split large chunks
                split_chunks = self._split_large_chunk(chunk)
                processed_chunks.extend(split_chunks)
            elif len(chunk.content) < self.min_chunk_size and processed_chunks:
                # Merge small chunks with previous chunk
                prev_chunk = processed_chunks[-1]
                if prev_chunk.heading_level <= chunk.heading_level:
                    # Merge content
                    merged_content = prev_chunk.content + '\n\n' + chunk.content
                    if len(merged_content) <= self.max_chunk_size:
                        prev_chunk.content = merged_content
                        prev_chunk.end_line = chunk.end_line
                        continue

                # If can't merge, add as is
                processed_chunks.append(chunk)
            else:
                processed_chunks.append(chunk)

        return processed_chunks

    def _split_large_chunk(self, chunk: MarkdownChunk) -> List[MarkdownChunk]:
        """
        Split a large chunk into smaller, coherent pieces

        Strategy:
        - Split at paragraph boundaries
        - Maintain heading context
        - Create sub-chunks with appropriate metadata
        """
        content = chunk.content
        paragraphs = re.split(r'\n\s*\n', content)

        if len(paragraphs) <= 1:
            # Can't split, return as is
            return [chunk]

        chunks = []
        current_content = []
        current_length = 0
        chunk_index = 0

        for para in paragraphs:
            para_length = len(para)

            # If adding this paragraph would exceed max size
            if current_length + para_length > self.max_chunk_size and current_content:
                # Create chunk from current content
                chunk_content = '\n\n'.join(current_content)
                if len(chunk_content) >= self.min_chunk_size:
                    sub_chunk = MarkdownChunk(
                        id=f"{chunk.id}_{chunk_index}",
                        content=chunk_content,
                        file_path=chunk.file_path,
                        start_line=chunk.start_line,  # Approximate
                        end_line=chunk.end_line,  # Approximate
                        heading_level=chunk.heading_level,
                        heading_text=f"{chunk.heading_text} (Part {chunk_index + 1})",
                        parent_heading=chunk.parent_heading,
                        chunk_type="markdown_split",
                        metadata={
                            **chunk.metadata,
                            'split_part': chunk_index + 1,
                            'original_chunk_id': chunk.id
                        }
                    )
                    chunks.append(sub_chunk)
                    chunk_index += 1

                # Start new chunk
                current_content = [para]
                current_length = para_length
            else:
                current_content.append(para)
                current_length += para_length

        # Add final chunk
        if current_content:
            chunk_content = '\n\n'.join(current_content)
            if len(chunk_content) >= self.min_chunk_size:
                sub_chunk = MarkdownChunk(
                    id=f"{chunk.id}_{chunk_index}",
                    content=chunk_content,
                    file_path=chunk.file_path,
                    start_line=chunk.start_line,
                    end_line=chunk.end_line,
                    heading_level=chunk.heading_level,
                    heading_text=f"{chunk.heading_text} (Part {chunk_index + 1})",
                    parent_heading=chunk.parent_heading,
                    chunk_type="markdown_split",
                    metadata={
                        **chunk.metadata,
                        'split_part': chunk_index + 1,
                        'original_chunk_id': chunk.id
                    }
                )
                chunks.append(sub_chunk)

        return chunks if chunks else [chunk]

    def is_markdown_file(self, file_path: str) -> bool:
        """Check if a file is a markdown file"""
        return Path(file_path).suffix.lower() in ['.md', '.markdown', '.mdx']

    def get_chunking_stats(self, chunks: List[MarkdownChunk]) -> Dict[str, Any]:
        """Get statistics about chunking results"""
        if not chunks:
            return {'total_chunks': 0}

        heading_levels = {}
        chunk_sizes = []

        for chunk in chunks:
            level = chunk.heading_level
            heading_levels[level] = heading_levels.get(level, 0) + 1
            chunk_sizes.append(len(chunk.content))

        return {
            'total_chunks': len(chunks),
            'heading_distribution': heading_levels,
            'avg_chunk_size': sum(chunk_sizes) / len(chunk_sizes) if chunk_sizes else 0,
            'min_chunk_size': min(chunk_sizes) if chunk_sizes else 0,
            'max_chunk_size': max(chunk_sizes) if chunk_sizes else 0,
            'chunks_within_limits': sum(
                1 for size in chunk_sizes
                if self.min_chunk_size <= size <= self.max_chunk_size
            )
        }
