#!/usr/bin/env python3
"""Test search_library quickly."""
import sys
import asyncio
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp')
from tools.search_library import search_library

async def main():
    print("Testing: search_library('FilteredElementCollector wall volume')", flush=True)
    results = await search_library("FilteredElementCollector wall volume", limit=3)
    for r in results:
        if "error" in r:
            print("ERROR:", r)
        elif "execute_revit_code_hint" in r:
            print("\n[HINT]", r["execute_revit_code_hint"][:100])
        else:
            print("\n--- Result ---")
            print("Title:", r.get("title"))
            print("URL:", r.get("url"))
            print("Date:", r.get("date"))
            print("Score:", r.get("similarity_score"))
            print("Excerpt:", r.get("excerpt", "")[:200])
            has_code = bool(r.get("code_snippet", "").strip())
            print("Has code:", has_code)

asyncio.run(main())
