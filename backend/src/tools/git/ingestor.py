"""
Git repository ingestor for CodeDoc QA
Handles cloning, file discovery, and basic repository management
"""

import os
import subprocess
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Set
import hashlib
import json
from dataclasses import dataclass

from ...core.database import db

@dataclass
class RepositoryInfo:
    id: str
    name: str
    path: str
    is_cloned: bool = False

from ...config.settings import settings


class GitIngestor:
    def __init__(self, base_path: Optional[str] = None):
        self.base_path = Path(base_path or settings.repos_base_path)
        self.base_path.mkdir(exist_ok=True)
        self.supported_extensions = set(settings.supported_extensions)
        self.max_file_size = settings.max_file_size

    def clone_repository(self, repo_url: str, repo_name: Optional[str] = None) -> RepositoryInfo:
        """Clone a git repository"""
        if not repo_name:
            repo_name = repo_url.split('/')[-1].replace('.git', '')

        repo_path = self.base_path / repo_name

        if repo_path.exists():
            print(f"Repository {repo_name} already exists at {repo_path}")
            return RepositoryInfo(
                id=self._generate_repo_id(repo_url, str(repo_path)),
                name=repo_name,
                path=str(repo_path),
                is_cloned=False
            )

        try:
            print(f"Cloning {repo_url} to {repo_path}")
            subprocess.run(['git', 'clone', repo_url, str(repo_path)],
                         check=True, capture_output=True)
            print(f"Successfully cloned {repo_name}")

            repo_info = RepositoryInfo(
                id=self._generate_repo_id(repo_url, str(repo_path)),
                name=repo_name,
                path=str(repo_path),
                is_cloned=True
            )

            # Add to database
            db.add_repository(repo_info.id, repo_info.name, repo_info.path)
            return repo_info

        except subprocess.CalledProcessError as e:
            print(f"Failed to clone repository: {e}")
            raise Exception(f"Failed to clone repository {repo_url}: {e}")

    def add_local_repository(self, repo_path: str) -> RepositoryInfo:
        """Add an existing local git repository"""
        repo_path = Path(repo_path)

        if not repo_path.exists():
            raise Exception(f"Repository path {repo_path} does not exist")

        if not (repo_path / '.git').exists():
            raise Exception(f"Path {repo_path} is not a git repository")

        repo_name = repo_path.name
        repo_id = self._generate_repo_id(repo_path.name, str(repo_path))

        # Add to database
        db.add_repository(repo_id, repo_name, str(repo_path))

        return RepositoryInfo(
            id=repo_id,
            name=repo_name,
            path=str(repo_path),
            is_cloned=False
        )

    def _generate_repo_id(self, name: str, path: str) -> str:
        """Generate a unique repository ID"""
        content = f"{name}:{path}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def discover_files(self, repo_path: str) -> List[Dict[str, str]]:
        """Discover all relevant files in a repository"""
        repo_path = Path(repo_path)
        files = []

        exclude_dirs = {'.git', 'node_modules', '__pycache__', '.pytest_cache',
                       'dist', 'build', '.next', 'target', '.vscode', '.idea', '.venv'}

        for file_path in repo_path.rglob('*'):
            if file_path.is_file():
                # Skip files in excluded directories
                if any(part in exclude_dirs for part in file_path.parts):
                    continue

                # Skip files that are too large
                file_size = file_path.stat().st_size
                if file_size > self.max_file_size:
                    continue

                # Include files with specified extensions
                if file_path.suffix.lower() in self.supported_extensions:
                    files.append({
                        'path': str(file_path.relative_to(repo_path)),
                        'absolute_path': str(file_path),
                        'extension': file_path.suffix.lower(),
                        'size': file_size
                    })

        return files

    def get_repository_info(self, repo_path: str) -> Dict:
        """Get detailed information about a repository"""
        repo_path = Path(repo_path)

        try:
            # Get git info
            result = subprocess.run(['git', 'log', '--oneline', '-10'],
                                  cwd=repo_path, capture_output=True, text=True)

            recent_commits = []
            if result.returncode == 0:
                recent_commits = [line.strip() for line in result.stdout.strip().split('\n') if line.strip()]

            # Get file count
            files = self.discover_files(str(repo_path))
            file_count = len(files)

            # Get total size
            total_size = sum(f['size'] for f in files)

            return {
                'name': repo_path.name,
                'path': str(repo_path),
                'file_count': file_count,
                'total_size': total_size,
                'recent_commits': recent_commits[:5],  # Last 5 commits
                'status': 'ready'
            }

        except Exception as e:
            return {
                'name': repo_path.name,
                'path': str(repo_path),
                'error': str(e),
                'status': 'error'
            }

    def list_repositories(self) -> List[Dict]:
        """List all managed repositories"""
        repos = []
        for repo_dir in self.base_path.iterdir():
            if repo_dir.is_dir() and (repo_dir / '.git').exists():
                info = self.get_repository_info(str(repo_dir))
                repos.append(info)
        return repos

# Global ingestor instance
ingestor = GitIngestor()
