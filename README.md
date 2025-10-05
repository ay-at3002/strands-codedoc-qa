# Strands CodeDoc QA

A sophisticated RAG (Retrieval-Augmented Generation) system for code repositories that combines the intelligence of Strands Agents with precision parsing and hybrid search capabilities.

## 🚀 Features

- **Multi-Agent Architecture**: Uses Strands Agents framework with specialized agents for repository analysis, code analysis, and Q&A
- **Hybrid Search**: Combines BM25 lexical search with kNN semantic search and BGE reranking
- **Advanced Parsing**: Tree-sitter AST parsing for Python, JavaScript, Go, and Rust + Markdown heading-based chunking
- **Vector Database**: SQLite with VSS (Vector Similarity Search) and FTS5 for hybrid storage
- **Local-First**: Ollama gpt-oss model integration with no external API dependencies
- **Modern Stack**: FastAPI backend with Next.js frontend structure

## 🏗️ Architecture

```
Ingest: Git clone → Tree-sitter chunker → Markdown chunker
Index: Embeddings (BGE) → SQLite VSS + FTS5
Retrieve: Hybrid search (BM25 + kNN) → BGE reranker
Answer: Strands Agents → Ollama gpt-oss → Citations
```

## 📋 Prerequisites

- Python 3.11+
- Ollama with gpt-oss model
- Git

## 🛠️ Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/ay-at3002/strands-codedoc-qa.git
   cd strands-codedoc-qa
   ```

2. **Set up the backend**
   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Install Ollama and download model**
   ```bash
   # Install Ollama (https://ollama.ai)
   ollama pull gpt-oss:20b
   ```

4. **Run the tests**
   ```bash
   # From project root
   python tests/test_simple.py
   ```

## 🚀 Usage

### Start the Backend Server

```bash
cd backend
source .venv/bin/activate
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### API Endpoints

- `POST /repositories/add` - Add a repository for analysis
- `POST /query` - Query the codebase with natural language
- `GET /repositories` - List indexed repositories

### Example Query

```python
import requests

response = requests.post("http://localhost:8000/query",
    json={
        "query": "How does the authentication system work?",
        "repo_id": "your-repo-id"
    }
)

print(response.json())
# Returns: {"answer": "...", "citations": [...], "metadata": {...}}
```

## 🧪 Testing

```bash
# Run the system verification test
python tests/test_simple.py

# Expected output:
# ✅ Settings loaded
# ✅ Parser initialized with 5 languages
# ✅ Search components available
# ✅ Agents orchestrator loaded
# 🎉 System is fully operational!
```

## 📁 Project Structure

```
strands-codedoc-qa/
├── backend/                    # FastAPI backend
│   ├── src/                   # Source code
│   │   ├── agents/           # Strands agents (Repository, Code, Q&A)
│   │   ├── config/           # Settings and configuration
│   │   ├── core/             # Core RAG components
│   │   │   ├── database/     # SQLite VSS + FTS5
│   │   │   ├── parsing/      # Tree-sitter + Markdown chunking
│   │   │   ├── rag/          # RAG pipeline orchestration
│   │   │   └── search/       # BM25 + Hybrid + Reranker
│   │   ├── models/           # Model providers (Ollama)
│   │   └── tools/            # Git ingestor and processing
│   ├── requirements.txt      # Python dependencies
│   └── pyproject.toml        # Project metadata
├── frontend/                  # Next.js frontend (structure only)
├── tests/                     # Test suite
│   ├── test_simple.py        # System verification
│   └── README.md             # Test documentation
├── docs/                      # Documentation
│   ├── architecture-analysis.md
│   └── hybrid-implementation-plan.md
├── PLAN.md                    # Project roadmap and phases
└── README.md                  # This file
```

## 🔧 Configuration

Key settings in `backend/src/config/settings.py`:

- **LLM**: Ollama gpt-oss:20b (configurable)
- **Embeddings**: BGE small (384d) via sentence-transformers
- **Reranker**: BGE reranker base
- **Database**: SQLite with VSS extension
- **Parsing**: Tree-sitter for 4 languages + Markdown

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `python tests/test_simple.py`
5. Commit your changes
6. Push to your fork
7. Create a Pull Request

## 📄 License

MIT License - see LICENSE file for details.

## 🙏 Acknowledgments

- [Strands Agents](https://github.com/StrandsAgents) - Multi-agent framework
- [Tree-sitter](https://tree-sitter.github.io/) - AST parsing
- [Ollama](https://ollama.ai) - Local LLM inference
- [Sentence Transformers](https://sbert.net/) - Embeddings
- [SQLite VSS](https://github.com/asg017/sqlite-vss) - Vector search

## 📞 Support

For questions or issues:
- Open an issue on GitHub
- Check the documentation in `docs/`
- Review `PLAN.md` for roadmap and current status
