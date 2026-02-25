import sys, os, json, asyncio
sys.path.insert(0, r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp")

# Test direct import
from tools.search_library import search_library
from tools.search_all import search_all

print("=== search_library: FilteredElementCollector wall volume ===", flush=True)
results = asyncio.run(search_library("FilteredElementCollector wall volume", limit=3))
if isinstance(results, list):
    print(f"Found {len(results)} results")
    for r in results:
        print(f"  [{round(r.get('similarity',0),3)}] {r.get('title','?')[:60]}")
        if r.get('code_snippet'):
            print(f"    Code: {r['code_snippet'][:80]}...")
else:
    print("ERROR:", results)

print("\n=== search_all: как получить площадь помещения ===", flush=True)
r2 = asyncio.run(search_all("как получить площадь помещения", limit=2))
if isinstance(r2, dict):
    print("best_source:", r2.get('best_source'))
    for src, items in r2.items():
        if src in ('docs','encyclopedias','library') and items:
            print(f"  {src}: {len(items)} results")
            if items:
                print(f"    Top: {items[0].get('title','')[:50] or items[0].get('name','')[:50]}")
else:
    print("ERROR:", r2)

print("\nDONE", flush=True)
