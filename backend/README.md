# Strands Agents CodeDoc QA Backend

A local RAG (Retrieval-Augmented Generation) system for code repositories with citation support using the Strands Agents framework.

## Features

- 🤖 **Multi-Agent System**: Repository analyzer, code analyzer, and Q&A expert agents
- 🔍 **Intelligent Code Chunking**: AI-powered code parsing and chunking
- 📚 **Vector Search**: Local embeddings with SQLite VSS
- 🎯 **Citation Support**: Line-level code citations
- 🚀 **Strands Agents Framework**: Production-ready agent orchestration

## Project Structure

```
backend/
├── src/
│   ├── __init__.py
│   ├── main.py              # FastAPI application
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py      # Configuration management
│   ├── models/
│   │   ├── __init__.py
│   │   └── providers.py     # Model provider management
│   ├── agents/
│   │   ├── __init__.py
│   │   └── orchestrator.py  # Agent orchestration
│   ├── core/
│   │   ├── __init__.py
│   │   ├── database/
│   │   │   ├── __init__.py
│   │   │   └── database.py  # SQLite database operations
│   │   └── rag/
│   │       ├── __init__.py
│   │       └── pipeline.py  # RAG pipeline implementation
│   └── tools/
│       ├── __init__.py
│       └── git/
│           ├── __init__.py
│           └── ingestor.py  # Git repository handling
├── main.py                  # Application entry point
├── pyproject.toml           # Project configuration
└── src/requirements.txt     # Dependencies (legacy)
```

## Installation

### Prerequisites

- Python 3.11+
- Git

### Setup

1. **Clone and navigate to backend:**
   ```bash
   cd backend
   ```

2. **Install dependencies:**
   ```bash
   pip install -e .
   ```

3. **Set up environment (optional):**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

## Configuration

The application uses Pydantic settings for configuration. Key settings include:

- `OLLAMA_HOST`: Ollama server URL (default: http://localhost:11434)
- `OLLAMA_MODEL`: Model to use (default: llama3.1)
- `DATABASE_PATH`: SQLite database path (default: ./codedoc.db)
- `REPOS_BASE_PATH`: Base directory for repositories (default: ./repos)

## Usage

### Development Server

```bash
python main.py
```

The server will start on `http://localhost:8000` with hot reload enabled.

### API Endpoints

- `GET /` - Health check and system info
- `GET /health` - Simple health check
- `POST /api/repositories` - Add a repository for indexing
- `GET /api/repositories` - List indexed repositories
- `POST /api/query` - Query repositories with RAG
- `GET /api/repositories/{repo_id}/chunks` - Get repository chunks
- `GET /api/status` - Comprehensive system status

## Model Providers

The system supports multiple model providers with automatic fallback:

1. **Ollama** (Primary) - Local LLM inference
2. **AWS Bedrock** (Cloud) - Managed model hosting
3. **LiteLLM** (Fallback) - Unified API access

## Agent Architecture

### Repository Analyzer Agent
- Handles repository cloning and file discovery
- Analyzes repository structure and metadata

### Code Analyzer Agent
- Performs intelligent code chunking
- Understands programming patterns and structure

### Q&A Expert Agent
- Processes natural language queries
- Provides contextual answers with citations

### RAG Pipeline
- Embeds code chunks using sentence-transformers
- Performs vector similarity search
- Generates citations and structured responses

## Development

### Code Quality

```bash
# Format code
black src/
isort src/

# Type checking
mypy src/

# Testing
pytest
```

### Pre-commit Hooks

```bash
pre-commit install
pre-commit run --all-files
```

## License

MIT License
