"""
Agent orchestrator for Strands Agents CodeDoc QA
Manages the multi-agent system for repository analysis and Q&A
"""

import logging
from typing import Dict, Any, Optional
from pathlib import Path

# Strands Agents
from strands.multiagent import Swarm
from strands_tools import calculator, file_read, shell

# Local imports
from ..models.providers import create_agent_with_fallback
from ..core.database import db
from ..tools.git import git_ingestor
from ..core.rag import rag_pipeline

# Configure logging
logger = logging.getLogger(__name__)


class CodeDocAgents:
    """
    Multi-agent orchestrator for CodeDoc QA system
    Following Strands Agents best practices with named agents and proper model providers
    """

    def __init__(self):
        try:
            logger.info("Initializing CodeDoc Agents...")

            # Initialize specialized agents with proper naming and model providers
            self.repo_analyzer = create_agent_with_fallback(
                name="repository_analyzer",
                system_prompt="""You are a repository analysis expert. You can process code repositories,
                analyze file structures, and extract meaningful information from codebases.
                You excel at understanding project organization and identifying key components.""",
                tools=[file_read, shell]
            )
            logger.info("Repository analyzer initialized")

            self.code_analyzer = create_agent_with_fallback(
                name="code_analyzer",
                system_prompt="""You are a code analysis expert. You can analyze code files,
                understand programming patterns, identify functions and classes, and provide
                insights about code structure and functionality.""",
                tools=[calculator, file_read]
            )
            logger.info("Code analyzer initialized")

            self.qa_expert = create_agent_with_fallback(
                name="qa_expert",
                system_prompt="""You are a documentation and code query expert. You can answer questions
                about codebases, provide explanations, and cite specific code locations.
                You excel at connecting code understanding with user requirements.""",
                tools=[file_read]
            )
            logger.info("Q&A expert initialized")

            # Multi-agent swarm for complex repository analysis
            self.analysis_swarm = Swarm([
                self.repo_analyzer,
                self.code_analyzer,
                self.qa_expert
            ])
            logger.info("Multi-agent swarm initialized")

        except Exception as e:
            logger.error(f"Failed to initialize agents: {e}")
            raise RuntimeError(f"Agent initialization failed: {e}")

    async def add_repository(self, repo_url: str) -> Dict[str, Any]:
        """
        Orchestrate repository addition using multi-agent workflow
        """
        try:
            logger.info(f"Adding repository: {repo_url}")

            # Step 1: Clone/add repository using git tools
            if repo_url.startswith(('http', 'git@')):
                repo_info = git_ingestor.clone_repository(repo_url)
            else:
                # Local repository path
                repo_info = git_ingestor.add_local_repository(repo_url)

            logger.info(f"Repository cloned: {repo_info.name} (ID: {repo_info.id})")

            # Step 2: Update database
            db.add_repository(repo_info.id, repo_info.name, repo_info.path)
            logger.info(f"Repository added to database: {repo_info.id}")

            # Step 3: Start async processing
            # In a production system, this would be handled by a task queue
            await self._process_repository_async(repo_info.id, repo_info.path)

            return {
                "repository_id": repo_info.id,
                "name": repo_info.name,
                "status": "processing",
                "message": f"Repository {repo_info.name} added and processing started"
            }

        except Exception as e:
            logger.error(f"Failed to add repository {repo_url}: {e}")
            return {
                "error": str(e),
                "status": "failed"
            }

    async def query_repository(self, query: str, repo_id: Optional[str] = None):
        """
        Query repository using RAG pipeline with agent coordination
        """
        try:
            # Use the RAG pipeline for intelligent retrieval and Q&A
            async for result in rag_pipeline.query_repository_stream(
                query=query,
                repo_id=repo_id,
                top_k=5
            ):
                yield result

        except Exception as e:
            yield {
                "answer": f"Error processing query: {str(e)}",
                "citations": [],
                "metadata": {"status": "error", "error": str(e)}
            }

    async def _process_repository_async(self, repo_id: str, repo_path: str) -> None:
        """
        Async repository processing using multi-agent analysis
        """
        try:
            # Use RAG pipeline to process the repository
            result = rag_pipeline.process_repository(repo_path, repo_id)

            # Update repository status based on processing result
            if result.get("status") == "completed":
                db.update_repository_status(repo_id, "completed")
            else:
                db.update_repository_status(repo_id, "failed")

        except Exception as e:
            print(f"Error processing repository {repo_id}: {str(e)}")
            db.update_repository_status(repo_id, "failed")

    def get_agent_status(self) -> Dict[str, Any]:
        """
        Get status of all agents in the system
        """
        def get_agent_info(agent):
            return {
                "name": getattr(agent, 'name', 'unnamed'),
                "model": str(type(getattr(agent, 'model', None)).__name__) if hasattr(agent, 'model') else 'unknown',
                "tools": getattr(agent, 'tool_names', []) if hasattr(agent, 'tool_names') else []
            }

        return {
            "repository_analyzer": get_agent_info(self.repo_analyzer),
            "code_analyzer": get_agent_info(self.code_analyzer),
            "qa_expert": get_agent_info(self.qa_expert),
            "analysis_swarm": {
                "agents": 3,  # repo_analyzer, code_analyzer, qa_expert
                "coordinator": "swarm"
            }
        }
