#!/usr/bin/env python3
"""Quick test for search_all."""
import sys
import asyncio
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp')
from tools.search_all import search_all

async def main():
    print("Testing search_all with code query...", flush=True)
    result = await search_all("how to get wall area code example", limit=2)
    print("best_source:", result["best_source"])
    print("library results:", len(result["library"]))
    print("docs results:", len(result["docs"]))
    print("encyclopedias results:", len(result["encyclopedias"]))
    
    lib = result["library"]
    if lib and "title" in lib[0]:
        print("Top library:", lib[0]["title"], "| score:", lib[0].get("similarity_score"))
    
    print()
    print("Testing with API reference query...", flush=True)
    result2 = await search_all("Wall LocationCurve", limit=2)
    print("best_source:", result2["best_source"])

asyncio.run(main())
