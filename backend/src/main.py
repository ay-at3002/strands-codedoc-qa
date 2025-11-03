"""
Strands Agents CodeDoc QA - FastAPI Application
A local RAG system for code repositories with citation support
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import uvicorn
import os
import asyncio
import json

# Local imports - new modular structure
from .config.settings import settings
from .agents import agents
from .core.database import db
from .tools.git import git_ingestor

# Initialize FastAPI app
app = FastAPI(
    title="Strands Agents CodeDoc QA API",
    description="Local RAG system for code repositories with citation support using Strands Agents",
    version="0.1.0"
)

# Configure CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Next.js dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
class Repository(BaseModel):
    id: str
    name: str
    path: str
    status: str

class QueryRequest(BaseModel):
    query: str
    repository_id: Optional[str] = None
    filters: Optional[Dict[str, Any]] = None

class QueryResponse(BaseModel):
    answer: str
    citations: List[Dict[str, Any]]
    metadata: Dict[str, Any]

class Chunk(BaseModel):
    id: str
    content: str
    file_path: str
    start_line: int
    end_line: int
    chunk_type: str  # 'code', 'markdown', 'commit'

# API Routes
@app.get("/")
async def root():
    """Root endpoint with system information"""
    agent_status = agents.get_agent_status()
    return {
        "message": "Strands Agents CodeDoc QA API",
        "status": "running",
        "framework": "strands-agents",
        "agents": agent_status
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "agents_initialized": True,
        "database_connected": True
    }

@app.post("/api/repositories")
async def add_repository(repo_path: str):
    """Add a repository for indexing using Strands Agents"""
    result = await agents.add_repository(repo_path)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result

@app.get("/api/repositories")
async def list_repositories():
    """List all indexed repositories"""
    try:
        # Get repositories from database instead of just filesystem
        repos_data = db.get_repositories()
        repos = []
        for repo in repos_data:
            # Add file count from chunks
            chunk_count = len(db.get_repository_chunks(repo['id']))
            repos.append({
                **repo,
                'file_count': chunk_count
            })
        return {"repositories": repos}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list repositories: {str(e)}")

@app.post("/api/query")
async def query_repository(request: QueryRequest):
    """Query a repository using Strands Agents RAG pipeline with streaming."""

    async def stream_generator():
        async for chunk in agents.query_repository(
            query=request.query,
            repo_id=request.repository_id
        ):
            yield json.dumps(chunk) + "\n"

    return StreamingResponse(stream_generator(), media_type="application/json")

@app.get("/api/repositories/{repo_id}/chunks")
async def get_repository_chunks(repo_id: str):
    """Get chunks for a repository"""
    try:
        chunks = db.get_repository_chunks(repo_id)
        return {"chunks": chunks}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get chunks: {str(e)}")

@app.get("/api/status")
async def get_system_status():
    """Get comprehensive system status"""
    try:
        agent_status = agents.get_agent_status()

        # Get repository statistics
        # This would be enhanced in production with proper queries
        repo_count = 0
        chunk_count = 0

        return {
            "status": "operational",
            "agents": agent_status,
            "repositories": {
                "total": repo_count,
                "indexed": repo_count
            },
            "chunks": {
                "total": chunk_count
            },
            "configuration": {
                "embedding_model": settings.embedding_model,
                "supported_extensions": list(settings.supported_extensions),
                "max_file_size": settings.max_file_size
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")

if __name__ == "__main__":
    port = int(os.getenv("PORT", settings.port))
    uvicorn.run(app, host=settings.host, port=port)
