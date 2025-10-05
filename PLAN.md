# CodeDoc QA (Local) — Repo & Docs Copilot

## Overview
A local RAG (Retrieval-Augmented Generation) system for code repositories with citation support, enabling natural language Q&A over codebases with line-level citations using the Strands Agents framework.

## Features
- Index code, documentation, and git history with AI-powered chunking
- Natural language Q&A with verifiable citations using Strands Agents
- Support for multiple programming languages with intelligent parsing
- Local-first architecture with SQLite + FTS5 + VSS
- Multi-agent system using Strands Agents framework (Repository, Code Analysis, Q&A agents)
- FastAPI backend with Next.js frontend
- Local-first design using Ollama with gpt-oss models

## Tech Stack (Hybrid Approach)
- **Agent Framework**: Strands Agents (strands-agents + strands-agents-tools) ✅
- **LLM**: Ollama gpt-oss:20b (connected and operational) ✅
- **Embeddings**: bge-small-en-v1.5 (384-d) ✅
- **Reranker**: bge-reranker-base ✅
- **Database**: SQLite + FTS5 (BM25) + sqlite-vss for vector search ✅
- **Backend**: Python 3.11 + FastAPI + Strands Agents ✅
- **Frontend**: Next.js 14, CodeMirror/Monaco
- **Code Parsing**: tree-sitter (AST) + AI-powered chunking ✅
- **Document Parsing**: markdown heading chunker ✅
- **Hybrid Search**: BM25 + kNN with reranking ✅

## Implementation Phases (Strands Agents Accelerated)

### Phase 1: Foundation ✅
- [x] Project skeleton (FastAPI, Next.js)
- [x] Git repository ingestor
- [x] SQLite schema with FTS5 + VSS
- [x] Strands Agents framework integration
- [x] Multi-agent system setup (Repository, Code Analysis, Q&A agents)

### Phase 2: Code Understanding (AI-Powered)
- [x] AI-powered code chunking using Strands Agents (vs manual AST parsing)
- [x] Embeddings generation with sentence-transformers
- [x] Vector search with sqlite-vss
- [ ] Enhanced file type detection with AI analysis

### Phase 3: RAG Integration (Hybrid Strands + Traditional) ✅
- [x] RAG pipeline with Strands Agents multi-agent coordination
- [x] Citation generation using specialized agents
- [x] Tree-sitter AST parsing integration
- [x] BM25 + kNN hybrid search implementation
- [x] BGE reranker for result quality
- [x] Markdown heading-based document chunking
- [ ] Streaming answers with citations
- [ ] Cross-repository search capabilities

### Phase 4: Advanced Features
- [ ] Git history integration with Strands analysis agents
- [ ] Commit/diff ingestion and analysis
- [ ] Time-based context filtering
- [ ] Agent-powered diff understanding

### Phase 5: Evaluation & Quality
- [ ] Evaluation harness using Strands Agents
- [ ] AI-generated test cases and evaluation
- [ ] Metrics tracking (nDCG, citation precision)
- [ ] Agent performance benchmarking

### Phase 6: UX Polish & Multi-Modal
- [ ] Search filters and advanced queries
- [ ] Pinned context with agent memory
- [ ] Error handling and loading states
- [ ] Multi-modal inputs (code + images)

### Phase 7: Performance & Scaling
- [ ] Caching layer with agent coordination
- [ ] Batch embeddings processing
- [ ] Agent swarm optimization
- [ ] Distributed processing capabilities

### Phase 8: Deployment & Production
- [ ] Docker Compose with Strands Agents
- [ ] Production documentation
- [ ] Performance benchmarks
- [ ] Additional Ollama model support and optimization

## Current Implementation Status
- [x] Basic FastAPI server setup with Strands Agents
- [x] SQLite database schema with vector search
- [x] Git repository ingestor
- [x] Strands Agents framework integration ✅
- [x] GPT-OSS model connected and operational ✅
- [x] Multi-agent RAG pipeline (Repository, Code Analysis, Q&A agents)
- [x] AI-powered code chunking and embeddings generation
- [ ] Frontend integration
- [ ] Streaming responses and advanced citations

## Getting Started

### Prerequisites
- Python 3.11+
- Node.js 18+
- Git

### Setup
1. Clone the repository
2. Set up Python environment with Strands Agents:
   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate  # or .venv\Scripts\activate on Windows
   pip install -r requirements.txt
   ```
3. Set up frontend:
   ```bash
   cd ../frontend
   npm install
   ```

### Running Locally
1. Start the backend:
   ```bash
   cd backend
   uvicorn main:app --reload
   ```
2. Start the frontend:
   ```bash
   cd frontend
   npm run dev
   ```

## License
MIT
