# CodeDoc QA Architecture Analysis

## Executive Summary

**Current State**: AI-first RAG system using Strands Agents framework with 6 specialized agents, strong orchestration but missing traditional RAG precision components.

**Key Finding**: Architecture evolved from planned traditional RAG pipeline to AI-orchestrated system, creating capability gaps in parsing precision and retrieval quality.

**Recommendation**: Implement hybrid approach combining Strands intelligence with traditional RAG components.

## Architecture Evolution Timeline

### Phase 1: Original Vision (Traditional RAG)
**Ingest**: `git clone → file walker → tree-sitter chunker → markdown chunker`  
**Index**: `embeddings → sqlite-vss; text into FTS5`  
**Retrieve**: `hybrid (BM25 + kNN) → optional rerank`  
**Answer**: `construct compact evidence pack → Ollama with citation-strict system prompt → JSON out`  
**UI**: `answer card + collapsible citations → jump to file:line or commit diff`

### Phase 2: Current Implementation (AI-First with Strands)

#### 1. Ingest Pipeline
```
✅ git clone → ✅ file walker → ❌ tree-sitter/markdown chunkers
                      ↓
            🤖 AI-powered chunking via Strands chunking_agent
```
**Gap**: Missing precise AST-based parsing for code understanding

#### 2. Index Pipeline
```
✅ embeddings → ⚠️ sqlite-vss (with FTS5 fallback); ✅ text into FTS5
```
**Gap**: No hybrid indexing strategy

#### 3. Retrieve Pipeline
```
❌ hybrid (BM25 + kNN) → ❌ optional rerank
   ↓
Basic vector similarity search (fallback to text search)
```
**Gap**: Missing proven information retrieval techniques

#### 4. Answer Pipeline
```
✅ construct evidence pack → ✅ Ollama with citation prompts → ✅ JSON out
   ↓
🤖 retrieval_agent + citation_agent coordinate response generation
```
**Strength**: AI-powered evidence construction exceeds original design

#### 5. UI Pipeline
```
❌ answer card + collapsible citations → jump to file:line or commit diff
```
**Gap**: Complete absence of user interface

## Agent Architecture Deep Dive

### Architecture Evolution
- **Planned**: 3 agents (Repository, Code Analysis, Q&A)
- **Actual**: 6 agents (3 orchestration + 3 technical)
- **Reason**: Strands framework naturally led to hierarchical agent design

### Current Agent Inventory

#### Orchestration Layer (High-Level Coordination)
- **repository_analyzer**: Git operations, repository cloning, file discovery
- **code_analyzer**: Code processing oversight, pattern recognition
- **qa_expert**: User interaction management, query answering
- **analysis_swarm**: Multi-agent coordination and orchestration

#### Technical Layer (Specialized Operations)
- **chunking_agent**: AI-powered code segmentation using GPT-OSS
- **retrieval_agent**: Semantic search and relevance ranking
- **citation_agent**: Accurate source reference generation

### Agent Communication Patterns
- **Intra-layer**: Agents within same layer coordinate via Strands Swarm
- **Inter-layer**: Orchestration agents delegate to technical agents
- **Model Fallback**: Automatic Ollama → Bedrock → Default progression

## Technology Stack Evolution

### Framework Migration
**BEFORE**: Traditional RAG components (tree-sitter, BM25, manual orchestration)  
**AFTER**: AI-first with Strands Agents (6 agents, automatic coordination)

### Current Stack
- **Agent Framework**: Strands Agents (multi-agent orchestration)
- **LLM**: GPT-OSS:20b (Ollama) with Bedrock fallback
- **Embeddings**: sentence-transformers/all-MiniLM-L6-v2
- **Database**: SQLite (FTS5 + VSS fallback)
- **Backend**: FastAPI with async agent coordination
- **Frontend**: Next.js (planned, not implemented)

## Critical Architecture Gaps

### 1. Parsing Precision Gap
- **Missing**: Tree-sitter AST parsing for code understanding
- **Impact**: AI chunking is intelligent but less precise than AST analysis
- **Risk**: May miss important code relationships and structures

### 2. Retrieval Quality Gap
- **Missing**: BM25 + kNN hybrid search
- **Current**: Basic vector similarity only
- **Impact**: Suboptimal search results and relevance ranking

### 3. User Experience Gap
- **Missing**: Complete frontend with citations and navigation
- **Impact**: No usable interface for end users

### 4. Evaluation Gap
- **Missing**: Quality metrics and evaluation harness
- **Impact**: Cannot measure or improve system performance

## Architectural Trade-offs Analysis

### Strands Agents Approach (Implemented)
**✅ Strengths:**
- Superior AI orchestration and coordination
- Dynamic multi-agent workflows
- Automatic model provider fallback
- Scalable agent patterns

**❌ Weaknesses:**
- Less precise than traditional parsing
- Missing proven RAG techniques
- Higher debugging complexity
- Over-engineered for MVP scope

### Traditional RAG Approach (Planned)
**✅ Strengths:**
- Precise AST-based code parsing
- Proven BM25 + kNN retrieval
- Predictable performance characteristics
- Standard, well-understood patterns

**❌ Weaknesses:**
- Manual orchestration complexity
- Less intelligent chunking
- Harder to extend with AI features
- Requires more infrastructure setup

## Decision-Making Process Review

### Root Cause Analysis
1. **Framework Choice**: Strands Agents selected for AI orchestration capabilities
2. **Architecture Drift**: AI-first approach naturally evolved away from traditional RAG
3. **Scope Creep**: 3 planned agents became 6 specialized agents
4. **Gap Creation**: Traditional components deprioritized for AI features

### Impact Assessment
- **Positive**: Strong AI foundation and orchestration capabilities
- **Negative**: Missing core RAG functionality and user interface
- **Result**: Technically impressive but functionally incomplete system

## Strategic Recommendations

### Immediate Actions (Phase 2 Priority)
1. **Add Tree-sitter Integration**
   ```python
   # Alongside AI chunking for precision parsing
   # tree_sitter_parser.parse(code) + strands_chunking_agent.analyze()
   ```

2. **Implement Hybrid Search**
   ```python
   # Combine BM25 lexical search with kNN semantic search
   # hybrid_results = bm25_search(query) + knn_search(embeddings)
   ```

3. **Build Minimum Viable UI**
   ```typescript
   // Basic answer cards with citation support
   // File:line navigation for code references
   ```

4. **Establish Evaluation Metrics**
   ```python
   # Citation accuracy, retrieval precision, answer quality
   # Automated evaluation harness
   ```

### Long-term Architecture (Phase 3+)
1. **Complete Hybrid Pipeline**: Tree-sitter + AI chunking
2. **Advanced Retrieval**: Reranking, query expansion, multi-modal search
3. **Full UI Implementation**: Rich citations, diff viewing, code navigation
4. **Performance Optimization**: Distributed agents, caching, batch processing

## Architecture Decision Log

### Decision 1: Strands Agents Framework Adoption
- **Date**: Implementation start
- **Context**: Chose AI orchestration over traditional RAG
- **Rationale**: Superior multi-agent coordination and scalability
- **Impact**: Strong AI foundation, missing traditional RAG precision
- **Status**: ✅ Good decision, but requires traditional component integration

### Decision 2: 6-Agent Hierarchical Architecture
- **Date**: Agent design phase
- **Context**: Expanded from 3 to 6 agents for specialization
- **Rationale**: Clear separation between orchestration and technical operations
- **Impact**: Highly maintainable but potentially over-engineered
- **Status**: ⚠️ Good design, monitor for MVP complexity

### Decision 3: SQLite with VSS Fallback
- **Date**: Database design phase
- **Context**: Chose local-first approach with vector capabilities
- **Rationale**: Privacy-focused, works without extensions
- **Impact**: Functional but suboptimal vector search performance
- **Status**: ✅ Pragmatic choice, acceptable for MVP

### Decision 4: GPT-OSS as Primary Model
- **Date**: Model selection phase
- **Context**: Chose local Ollama model over cloud providers
- **Rationale**: Privacy, cost, and local-first architecture alignment
- **Impact**: Excellent performance, requires local GPU/CPU resources
- **Status**: ✅ Strong choice for target use case

## Implementation Priority Matrix

| Component | Current Status | Business Impact | Technical Risk | Priority |
|-----------|----------------|----------------|----------------|----------|
| Tree-sitter Parsing | ❌ Missing | High | Medium | 🔴 Critical |
| Hybrid BM25 + kNN Search | ❌ Missing | High | High | 🔴 Critical |
| Basic UI (Answer Cards) | ❌ Missing | High | Low | 🟡 High |
| Citation Navigation | ❌ Missing | Medium | Medium | 🟡 High |
| Re-ranking System | ❌ Missing | Medium | High | 🟢 Medium |
| Performance Optimization | ❌ Not started | Low | Medium | 🟢 Low |

## Conclusion & Next Steps

### Current Architecture Assessment
**Strength**: Excellent AI orchestration foundation with Strands Agents  
**Weakness**: Missing traditional RAG precision and user interface  
**Result**: Technically sophisticated but functionally incomplete

### Recommended Development Path

**Phase 2A: Critical Gaps** (Immediate - 2 weeks)
- Implement tree-sitter parsing alongside AI chunking
- Add BM25 + kNN hybrid search
- Build basic answer card UI

**Phase 2B: Quality Enhancement** (Following - 2 weeks)
- Add citation navigation and file:line jumping
- Implement reranking system
- Establish evaluation metrics

**Phase 3: Production Ready** (Future - 4 weeks)
- Complete UI implementation
- Performance optimization
- Advanced features (multi-modal, etc.)

### Success Criteria
- ✅ Precise code parsing (tree-sitter + AI)
- ✅ High-quality retrieval (hybrid search)
- ✅ Usable interface (answer cards + citations)
- ✅ Measurable quality (evaluation metrics)

## Hybrid Approach Implementation Plan

### Phase 2C: Hybrid Strands + Traditional RAG (Recommended)

**Keep Strands Agents orchestration while adding missing traditional components:**

#### Strands Layer (Keep - AI Orchestration)
```
🤖 Multi-Agent Coordination (6 agents)
├── Orchestration agents for workflow management
├── Technical agents for specialized tasks
├── Intelligent agent communication and handoffs
└── Automatic model fallback and error recovery
```

#### Traditional RAG Layer (Add - Precision Components)
```
🔧 Enhanced Parsing & Retrieval
├── Tree-sitter AST parsing alongside AI chunking
├── BM25 + kNN hybrid search implementation
├── BGE reranker for result quality improvement
└── Markdown heading-based document chunking
```

#### Implementation Strategy
```
1. Parallel Parsing: Tree-sitter + AI chunking
2. Hybrid Search: BM25 lexical + kNN semantic
3. Quality Enhancement: BGE reranking
4. Strands Integration: Orchestrate all components via agents
```

### Benefits of Hybrid Approach
- ✅ **AI Intelligence**: Strands orchestration capabilities
- ✅ **Parsing Precision**: Tree-sitter AST analysis
- ✅ **Retrieval Quality**: BM25 + kNN + reranking
- ✅ **Scalability**: Agent-based coordination
- ✅ **Innovation**: Best of both traditional and AI approaches

**The architecture has evolved into a sophisticated AI-first system that now needs traditional RAG components to achieve functional completeness. The hybrid approach provides the optimal solution.**
