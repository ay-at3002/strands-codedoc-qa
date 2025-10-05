# Tests Directory

This directory contains documentation for testing the Strands CodeDoc QA system.

## Test Organization

Tests are located in a dedicated `tests/` directory at the project root for clean separation from application code:

```
project_root/
├── backend/
│   └── [application code]
└── tests/
    ├── test_simple.py      # ✅ System verification test
    └── README.md           # This documentation
```

## Running Tests

From the project root directory:

```bash
cd /path/to/strands-codedoc-qa
python tests/test_simple.py
```

## Current Testing

The system uses a simple verification test (`test_simple.py`) that checks:
- ✅ Core component imports
- ✅ Configuration loading
- ✅ Basic functionality
