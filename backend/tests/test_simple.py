#!/usr/bin/env python3
"""
Simple test to verify the system works
"""

import sys
import os
from pathlib import Path

# Dynamic path setup for tests
test_dir = Path(__file__).parent
backend_dir = test_dir.parent
src_dir = backend_dir / 'src'

# Ensure src directory is in path
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

def main():
    """Run the system tests"""
    print("Testing Strands CodeDoc QA system...")

    try:
        # Use absolute imports with the calculated src path
        import importlib.util

        # Load settings module
        settings_spec = importlib.util.spec_from_file_location("src.config.settings", src_dir / "config" / "settings.py")
        settings_module = importlib.util.module_from_spec(settings_spec)
        settings_spec.loader.exec_module(settings_module)
        settings = settings_module.settings
        print("✅ Settings loaded")

        # Load parsing module
        parsing_spec = importlib.util.spec_from_file_location("src.core.parsing", src_dir / "core" / "parsing" / "__init__.py")
        parsing_module = importlib.util.module_from_spec(parsing_spec)
        parsing_spec.loader.exec_module(parsing_module)
        TreeSitterParser = parsing_module.TreeSitterParser
        parser = TreeSitterParser()
        print(f"✅ Parser initialized with {len(parser.get_supported_languages())} languages")

        # Load search module
        search_spec = importlib.util.spec_from_file_location("src.core.search", src_dir / "core" / "search" / "__init__.py")
        search_module = importlib.util.module_from_spec(search_spec)
        search_spec.loader.exec_module(search_module)
        BM25Search = search_module.BM25Search
        HybridSearch = search_module.HybridSearch
        print("✅ Search components available")

        # Load agents module
        agents_spec = importlib.util.spec_from_file_location("src.agents", src_dir / "agents" / "__init__.py")
        agents_module = importlib.util.module_from_spec(agents_spec)
        agents_spec.loader.exec_module(agents_module)
        agents = agents_module.agents
        print("✅ Agents orchestrator loaded")

        print("🎉 System is fully operational!")

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
