# Hybrid Strands + Traditional RAG Implementation Plan

## Overview
Implementation plan for combining Strands Agents orchestration with traditional RAG components to achieve optimal code documentation and Q&A performance.

## Current Architecture Status
- ✅ **Strands Layer**: 6-agent orchestration system operational
- ✅ **Basic RAG**: Vector search with FTS5 fallback
- ❌ **Missing**: Tree-sitter, BM25, reranking, markdown parsing

## Implementation Strategy

### Phase 3A: Core Hybrid Components (Priority 1-4)

#### 1. Tree-sitter Integration (Foundation)
**Goal**: Add precise AST-based code parsing alongside AI chunking
**Components**:
- Install tree-sitter and language parsers
- Create AST parsing utilities
- Integrate with existing chunking pipeline
- Parallel processing: tree-sitter + AI chunking

**Files to create/modify**:
- `backend/src/core/parsing/tree_sitter_parser.py`
- `backend/src/core/parsing/__init__.py`
- Update `backend/src/core/rag/pipeline.py`

**Success Criteria**:
- Parse Python, JavaScript, TypeScript, Go, Rust
- Extract functions, classes, imports
- Generate structured code chunks
- Performance: < 100ms per file

#### 2. BGE Embeddings Upgrade (Quality)
**Goal**: Switch to specialized embeddings for better retrieval
**Components**:
- Install BGE models (bge-small-en-v1.5 or bge-code-small)
- Update embedding configuration
- Re-embed existing chunks (migration)
- Optimize for code vs natural language

**Files to modify**:
- `backend/src/config/settings.py`
- `backend/src/core/rag/pipeline.py`
- Migration script for re-embedding

**Success Criteria**:
- Better semantic similarity for code
- Maintained 384-dimension compatibility
- Improved retrieval relevance

#### 3. BM25 Search Implementation (Retrieval)
**Goal**: Add lexical search component for hybrid retrieval
**Components**:
- Implement BM25 algorithm in SQLite FTS5
- Create hybrid scoring (BM25 + kNN)
- Update search pipeline
- Optimize query processing

**Files to create/modify**:
- `backend/src/core/search/bm25_search.py`
- `backend/src/core/search/hybrid_search.py`
- Update `backend/src/core/rag/pipeline.py`

**Success Criteria**:
- BM25 lexical search operational
- Hybrid scoring algorithm
- Improved precision/recall metrics

#### 4. BGE Reranker Integration (Quality)
**Goal**: Add result quality improvement through reranking
**Components**:
- Install BGE reranker model
- Implement reranking pipeline
- Integrate with search results
- Performance optimization

**Files to create**:
- `backend/src/core/search/reranker.py`
- Update search pipeline integration

**Success Criteria**:
- Top-k results reranked by relevance
- Measurable quality improvement
- Configurable reranking threshold

### Phase 3B: Enhanced Processing (Priority 5-7)

#### 5. Markdown Heading Chunker
**Goal**: Implement document structure-aware chunking
**Components**:
- Markdown AST parsing
- Heading-based chunk boundaries
- Metadata extraction
- Integration with existing pipeline

#### 6. Component Integration
**Goal**: Seamlessly combine AI and traditional components
**Components**:
- Unified pipeline orchestration
- Strands agent coordination
- Performance monitoring
- Error handling and fallbacks

#### 7. End-to-End Testing
**Goal**: Validate complete hybrid pipeline
**Components**:
- Integration tests
- Performance benchmarks
- Quality metrics
- User acceptance testing

## Technical Architecture

### Hybrid Pipeline Flow
```
Input Query
    ↓
Strands Orchestration Layer
├── Parse query intent
├── Coordinate retrieval strategy
└── Route to appropriate components
    ↓
Parallel Processing
├── Tree-sitter parsing (precise AST)
├── AI chunking (intelligent segmentation)
└── Markdown parsing (document structure)
    ↓
Hybrid Retrieval
├── BM25 lexical search
├── kNN semantic search
└── BGE reranking
    ↓
Strands Answer Generation
├── Evidence compilation
├── Citation generation
└── Response formatting
```

### Component Dependencies
```
tree-sitter → Core parsing
├── tree-sitter-python
├── tree-sitter-javascript
├── tree-sitter-typescript
└── tree-sitter-go

BGE Models → Embeddings & reranking
├── BAAI/bge-small-en-v1.5
├── BAAI/bge-reranker-base
└── sentence-transformers integration

BM25 → Search
├── SQLite FTS5 with BM25 scoring
├── Custom ranking algorithms
└── Hybrid search coordination
```

## Implementation Timeline

### Week 1: Tree-sitter Foundation
- [ ] Install tree-sitter and parsers
- [ ] Create AST parsing utilities
- [ ] Integrate with chunking pipeline
- [ ] Test parsing accuracy

### Week 2: BGE Upgrade & BM25
- [ ] Switch to BGE embeddings
- [ ] Implement BM25 search
- [ ] Create hybrid search pipeline
- [ ] Performance benchmarking

### Week 3: Reranker & Integration
- [ ] Add BGE reranker
- [ ] Markdown chunking
- [ ] Full pipeline integration
- [ ] End-to-end testing

## Risk Mitigation

### Technical Risks
- **Performance Impact**: Tree-sitter parsing may slow ingestion
  - Mitigation: Parallel processing, caching, selective parsing

- **Model Compatibility**: BGE models may require different dimensions
  - Mitigation: Maintain compatibility, migration strategy

- **Complexity**: Hybrid pipeline increases system complexity
  - Mitigation: Modular design, comprehensive testing

### Quality Risks
- **Retrieval Degradation**: Changes may affect search quality
  - Mitigation: A/B testing, quality metrics, rollback capability

- **Parsing Errors**: Tree-sitter may fail on complex code
  - Mitigation: Fallback to AI chunking, error handling

## Success Metrics

### Performance Metrics
- **Ingestion Speed**: < 200ms per file (tree-sitter + AI)
- **Query Latency**: < 500ms end-to-end
- **Search Precision**: > 80% relevant results in top-5
- **Memory Usage**: < 2GB for models + data

### Quality Metrics
- **Parsing Accuracy**: > 95% AST extraction success
- **Retrieval Quality**: +20% improvement vs current baseline
- **Citation Accuracy**: > 90% correct source references
- **User Satisfaction**: Qualitative feedback on answer quality

## Rollback Strategy

### Component Isolation
- Each traditional component can be disabled independently
- Fallback to AI-only pipeline if needed
- Feature flags for gradual rollout

### Migration Safety
- Database migration scripts for re-embedding
- Backward compatibility with existing data
- Gradual rollout with monitoring

## Next Steps

**Immediate Action**: Start with tree-sitter integration as it provides the foundation for all other components.

**Priority Order**: Tree-sitter → BGE Embeddings → BM25 → Reranker → Markdown → Integration

**Testing Strategy**: Unit tests → Integration tests → Performance tests → User acceptance

---

**This hybrid approach will deliver the best of both worlds: AI intelligence from Strands orchestration combined with the precision and reliability of traditional RAG techniques.**
