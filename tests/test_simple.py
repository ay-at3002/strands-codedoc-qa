#!/usr/bin/env python3
"""
Simple test to verify the system works
"""

import sys
import os
import subprocess
from pathlib import Path

def main():
    """Run the system tests by delegating to backend directory"""
    test_dir = Path(__file__).parent
    backend_dir = test_dir.parent / 'backend'  # backend is at the same level as tests

    print("Testing Strands CodeDoc QA system...")

    # Change to backend directory and run the test there
    try:
        result = subprocess.run(
            [sys.executable, '-c', '''
import sys
sys.path.insert(0, "src")
from src.config.settings import settings
print("✅ Settings loaded")
from src.core.parsing import TreeSitterParser
parser = TreeSitterParser()
print(f"✅ Parser initialized with {len(parser.get_supported_languages())} languages")
from src.core.search import BM25Search, HybridSearch
print("✅ Search components available")
from src.agents import agents
print("✅ Agents orchestrator loaded")
print("🎉 System is fully operational!")
'''],
            cwd=backend_dir,
            capture_output=True,
            text=True,
            env={**os.environ, 'VIRTUAL_ENV': str(backend_dir / '.venv'), 'PATH': f"{backend_dir / '.venv' / 'bin'}:{os.environ['PATH']}"}
        )

        if result.returncode == 0:
            print(result.stdout.strip())
            return 0
        else:
            print(f"❌ Test failed: {result.stderr.strip()}")
            return 1

    except Exception as e:
        print(f"❌ Error running test: {e}")
        return 1

if __name__ == "__main__":
    exit(main())
