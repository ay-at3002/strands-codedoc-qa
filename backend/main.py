#!/usr/bin/env python3
"""
Strands Agents CodeDoc QA - Application Entry Point
"""

import uvicorn
from src.main import app
from src.config.settings import settings

if __name__ == "__main__":
    print("🚀 Starting Strands Agents CodeDoc QA Server")
    print(f"📍 Host: {settings.host}")
    print(f"🔌 Port: {settings.port}")
    print(f"🤖 Framework: Strands Agents")
    print(f"💾 Database: {settings.database_path}")
    print(f"📚 Repos: {settings.repos_base_path}")

    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
        reload_dirs=["src"]
    )
