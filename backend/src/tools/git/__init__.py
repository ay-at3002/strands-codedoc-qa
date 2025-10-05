"""
Git repository tools for Strands Agents CodeDoc QA
"""

from .ingestor import GitIngestor, RepositoryInfo

# Global ingestor instance
git_ingestor = GitIngestor()

__all__ = ["GitIngestor", "RepositoryInfo", "git_ingestor"]
