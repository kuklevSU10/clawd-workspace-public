# revit-docs-mcp

MCP server for Revit API documentation and construction knowledge base.

Provides LLMs with access to Revit API docs, construction encyclopedias,
and related resources through the Model Context Protocol.

## Tools

| Tool | Description | Status |
|------|-------------|--------|
| `search_docs` | Search Revit API docs (revitapidocs.com + rvtdocs.com) | Ready |
| `retrieve_doc` | Get full documentation for a single API entity | Ready |
| `retrieve_docs` | Batch retrieve multiple doc pages | Ready |
| `search_library` | Search Building Coder Blog (semantic) | Stub (TODO) |
| `search_encyclopedias` | Full-text search across construction encyclopedias | Ready |
| `search_sdk` | Search Revit SDK samples and CHM docs | Stub (TODO) |

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run with stdio transport (for mcporter)
python main.py
```

### Add to mcporter

```bash
npx mcporter add revit-docs \
  --command "python" \
  --args "main.py" \
  --transport stdio \
  --cwd "C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp"
```

## Architecture

- **Search**: Uses rvtdocs.com POST API + Constructor.io autocomplete API
- **Retrieval**: Fetches from rvtdocs.com (preferred) or revitapidocs.com
- **Cache**: SQLite (cache/docs.db) with configurable TTL
- **Encyclopedias**: SQLite FTS5 index over Markdown files
- **Transport**: stdio (for mcporter integration)

## Cache

- Search results: 7 days TTL
- Documentation pages: 30 days TTL
- Encyclopedia index: Rebuilt when source files change

## Encyclopedias

Indexed from skills directory:
- kladka (masonry/brickwork) - ENCYCLOPEDIA_FINAL.md
- monolit (concrete) - ENCYCLOPEDIA_MONOLIT.md
- krovlya (roofing) - ENCYCLOPEDIA_KROVLYA.md
- fasad (facades) - ENCYCLOPEDIA_FASAD.md
- ovik (HVAC) - ENCYCLOPEDIA_OVIK.md
- electro (electrical) - ENCYCLOPEDIA_ELECTRO.md

## Requirements

- Python 3.10+ (tested with 3.14)
- mcp >= 1.0.0
- httpx >= 0.27.0
- beautifulsoup4 >= 4.12.0
- lxml >= 5.0.0
