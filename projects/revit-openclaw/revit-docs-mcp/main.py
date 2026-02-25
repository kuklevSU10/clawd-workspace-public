"""
revit-docs-mcp: MCP server for Revit API documentation.

Provides tools for searching and retrieving Revit API documentation,
construction encyclopedias, and related resources.

Transport: stdio (for mcporter integration)
"""
import sys
import os

# Ensure utf-8 output on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from mcp.server.fastmcp import FastMCP

# Create the MCP server
mcp = FastMCP("revit-docs-mcp")

# --- Register tools ---

from tools.search_docs import search_docs
from tools.retrieve_doc import retrieve_doc
from tools.retrieve_docs import retrieve_docs
from tools.search_library import search_library
from tools.search_encyclopedias import search_encyclopedias
from tools.search_sdk import search_sdk, retrieve_sdk_type
from tools.search_all import search_all
from tools.search_api_full import search_api_full, get_api_member

mcp.tool()(search_docs)
mcp.tool()(retrieve_doc)
mcp.tool()(retrieve_docs)
mcp.tool()(search_library)
mcp.tool()(search_encyclopedias)
mcp.tool()(search_sdk)
mcp.tool()(retrieve_sdk_type)
mcp.tool()(search_all)
mcp.tool()(search_api_full)
mcp.tool()(get_api_member)


def main():
    """Run the MCP server with stdio transport."""
    print("[revit-docs-mcp] Starting server (stdio)...", file=sys.stderr, flush=True)
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
