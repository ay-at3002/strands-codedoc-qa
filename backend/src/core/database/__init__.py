"""
Database module for Strands Agents CodeDoc QA
"""

from .database import Database

# Global database instance
db = Database()

__all__ = ["Database", "db"]
