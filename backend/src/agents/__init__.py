"""
Agent orchestrator and specialized agents for Strands Agents CodeDoc QA
"""

from .orchestrator import CodeDocAgents

# Global agents instance
agents = CodeDocAgents()

__all__ = ["CodeDocAgents", "agents"]
