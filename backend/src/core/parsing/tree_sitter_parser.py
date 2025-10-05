"""
Tree-sitter AST parser for precise code analysis
Provides structured code chunking based on AST parsing
"""

import tree_sitter
from tree_sitter import Language, Parser
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
import hashlib


@dataclass
class CodeChunk:
    """Represents a structured code chunk from AST parsing"""
    id: str
    content: str
    file_path: str
    start_line: int
    end_line: int
    chunk_type: str  # 'function', 'class', 'method', 'struct', etc.
    name: str  # function/class name
    language: str
    parent_context: Optional[str] = None  # containing class/function
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class TreeSitterParser:
    """
    Tree-sitter based code parser for multiple programming languages
    Provides precise AST-based code chunking
    """

    def __init__(self):
        # Initialize parsers for different languages
        self.parsers = {}
        self._setup_parsers()

    def _setup_parsers(self):
        """Set up tree-sitter parsers for supported languages"""
        try:
            # Python
            from tree_sitter_python import language as py_lang
            self.parsers['python'] = self._create_parser(py_lang, 'python')
        except ImportError:
            print("Warning: tree-sitter-python not available")

        try:
            # JavaScript/TypeScript
            from tree_sitter_javascript import language as js_lang
            self.parsers['javascript'] = self._create_parser(js_lang, 'javascript')
            self.parsers['typescript'] = self._create_parser(js_lang, 'typescript')
        except ImportError:
            print("Warning: tree-sitter-javascript not available")

        try:
            # Go
            from tree_sitter_go import language as go_lang
            self.parsers['go'] = self._create_parser(go_lang, 'go')
        except ImportError:
            print("Warning: tree-sitter-go not available")

        try:
            # Rust
            from tree_sitter_rust import language as rust_lang
            self.parsers['rust'] = self._create_parser(rust_lang, 'rust')
        except ImportError:
            print("Warning: tree-sitter-rust not available")

    def _create_parser(self, language_func, lang_name: str) -> Parser:
        """Create and configure a parser for a specific language"""
        from tree_sitter import Language
        parser = Parser()
        parser.language = Language(language_func())
        return parser

    def parse_file(self, file_path: str) -> List[CodeChunk]:
        """
        Parse a code file and extract structured chunks
        Returns list of CodeChunk objects with AST-based boundaries
        """
        file_path = Path(file_path)

        # Determine language from file extension
        language = self._detect_language(file_path)
        if not language or language not in self.parsers:
            return []

        try:
            # Read file content
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            if not content.strip():
                return []

            # Parse with tree-sitter
            parser = self.parsers[language]
            tree = parser.parse(content.encode('utf-8'))

            if not tree:
                return []

            # Extract chunks based on language-specific patterns
            chunks = self._extract_chunks(tree, content, str(file_path), language)

            return chunks

        except Exception as e:
            print(f"Error parsing {file_path}: {e}")
            return []

    def _detect_language(self, file_path: Path) -> Optional[str]:
        """Detect programming language from file extension"""
        extension_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.jsx': 'javascript',
            '.ts': 'typescript',
            '.tsx': 'typescript',
            '.go': 'go',
            '.rs': 'rust',
        }

        return extension_map.get(file_path.suffix.lower())

    def _extract_chunks(self, tree, content: str, file_path: str, language: str) -> List[CodeChunk]:
        """Extract code chunks from AST based on language-specific patterns"""
        chunks = []

        if language == 'python':
            chunks.extend(self._extract_python_chunks(tree, content, file_path))
        elif language in ['javascript', 'typescript']:
            chunks.extend(self._extract_javascript_chunks(tree, content, file_path, language))
        elif language == 'go':
            chunks.extend(self._extract_go_chunks(tree, content, file_path))
        elif language == 'rust':
            chunks.extend(self._extract_rust_chunks(tree, content, file_path))

        return chunks

    def _extract_python_chunks(self, tree, content: str, file_path: str) -> List[CodeChunk]:
        """Extract Python-specific code chunks (functions, classes, methods)"""
        chunks = []

        def traverse(node, parent_context=None):
            if node.type in ['function_definition', 'class_definition']:
                chunk = self._create_chunk_from_node(
                    node, content, file_path, 'python',
                    'function' if node.type == 'function_definition' else 'class',
                    parent_context
                )
                if chunk:
                    chunks.append(chunk)

                    # For classes, traverse methods
                    if node.type == 'class_definition':
                        class_name = self._get_node_name(node, content)
                        for child in node.children:
                            if child.type == 'block':
                                traverse(child, class_name)

            # Continue traversal
            for child in node.children:
                traverse(child, parent_context)

        traverse(tree.root_node)
        return chunks

    def _extract_javascript_chunks(self, tree, content: str, file_path: str, language: str) -> List[CodeChunk]:
        """Extract JavaScript/TypeScript code chunks"""
        chunks = []

        def traverse(node, parent_context=None):
            if node.type in ['function_declaration', 'method_definition', 'class_declaration', 'arrow_function']:
                chunk_type = {
                    'function_declaration': 'function',
                    'method_definition': 'method',
                    'class_declaration': 'class',
                    'arrow_function': 'function'
                }.get(node.type, 'function')

                chunk = self._create_chunk_from_node(
                    node, content, file_path, language, chunk_type, parent_context
                )
                if chunk:
                    chunks.append(chunk)

            for child in node.children:
                traverse(child, parent_context)

        traverse(tree.root_node)
        return chunks

    def _extract_go_chunks(self, tree, content: str, file_path: str) -> List[CodeChunk]:
        """Extract Go code chunks (functions, methods, structs)"""
        chunks = []

        def traverse(node, parent_context=None):
            if node.type in ['function_declaration', 'method_declaration', 'type_declaration']:
                chunk_type = {
                    'function_declaration': 'function',
                    'method_declaration': 'method',
                    'type_declaration': 'type'
                }.get(node.type, 'function')

                chunk = self._create_chunk_from_node(
                    node, content, file_path, 'go', chunk_type, parent_context
                )
                if chunk:
                    chunks.append(chunk)

            for child in node.children:
                traverse(child, parent_context)

        traverse(tree.root_node)
        return chunks

    def _extract_rust_chunks(self, tree, content: str, file_path: str) -> List[CodeChunk]:
        """Extract Rust code chunks (functions, methods, structs, impls)"""
        chunks = []

        def traverse(node, parent_context=None):
            if node.type in ['function_item', 'struct_item', 'impl_item', 'trait_item']:
                chunk_type = {
                    'function_item': 'function',
                    'struct_item': 'struct',
                    'impl_item': 'impl',
                    'trait_item': 'trait'
                }.get(node.type, 'function')

                chunk = self._create_chunk_from_node(
                    node, content, file_path, 'rust', chunk_type, parent_context
                )
                if chunk:
                    chunks.append(chunk)

            for child in node.children:
                traverse(child, parent_context)

        traverse(tree.root_node)
        return chunks

    def _create_chunk_from_node(self, node, content: str, file_path: str,
                               language: str, chunk_type: str, parent_context: Optional[str]) -> Optional[CodeChunk]:
        """Create a CodeChunk from a tree-sitter node"""
        try:
            # Get node boundaries
            start_line = node.start_point[0] + 1  # Convert to 1-indexed
            end_line = node.end_point[0] + 1
            start_char = node.start_byte
            end_char = node.end_byte

            # Extract content
            chunk_content = content[start_char:end_char].strip()

            if not chunk_content:
                return None

            # Get name if available
            name = self._get_node_name(node, content) or f"{chunk_type}_{start_line}"

            # Generate unique ID
            chunk_id = hashlib.sha256(
                f"{file_path}:{chunk_type}:{name}:{start_line}:{end_line}".encode()
            ).hexdigest()[:16]

            return CodeChunk(
                id=chunk_id,
                content=chunk_content,
                file_path=file_path,
                start_line=start_line,
                end_line=end_line,
                chunk_type=chunk_type,
                name=name,
                language=language,
                parent_context=parent_context,
                metadata={
                    'ast_node_type': node.type,
                    'confidence': 'high',  # AST-based parsing is precise
                    'parsing_method': 'tree_sitter'
                }
            )

        except Exception as e:
            print(f"Error creating chunk from node: {e}")
            return None

    def _get_node_name(self, node, content: str) -> Optional[str]:
        """Extract name from AST node (function name, class name, etc.)"""
        # Look for identifier nodes within the current node
        def find_identifier(node):
            if node.type in ['identifier', 'type_identifier']:
                start, end = node.start_byte, node.end_byte
                return content[start:end]

            for child in node.children:
                result = find_identifier(child)
                if result:
                    return result
            return None

        return find_identifier(node)

    def get_supported_languages(self) -> List[str]:
        """Get list of supported programming languages"""
        return list(self.parsers.keys())

    def is_language_supported(self, language: str) -> bool:
        """Check if a language is supported"""
        return language in self.parsers
