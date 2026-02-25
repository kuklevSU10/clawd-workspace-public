import asyncio, sys
sys.path.insert(0, r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp")
from tools.search_api_full import search_api_full, get_api_member

async def main():
    print("=== Поиск 'GetWidth' ===")
    results = await search_api_full("GetWidth", limit=5)
    for r in results:
        print(f"  [{r['type']}] {r['name']} | {r['namespace']}")
        if r.get('summary'): print(f"    {r['summary'][:100]}")
        if r.get('params'): print(f"    params: {r['params'][:80]}")

    print("\n=== Поиск метода 'Transaction' ===")
    results = await search_api_full("Transaction", member_type="Type",
                                     namespace="Autodesk.Revit.DB", limit=3)
    for r in results:
        print(f"  [{r['type']}] {r['full_name']}")
        if r.get('summary'): print(f"    {r['summary'][:120]}")

    print("\n=== Поиск BuiltInParameter WALL ===")
    results = await search_api_full("WALL_ATTR_WIDTH_PARAM", member_type="Field", limit=3)
    for r in results:
        print(f"  {r['name']}: {r['summary'][:100]}")

    print("\n=== get_api_member FilteredElementCollector ===")
    r = await get_api_member("Autodesk.Revit.DB.FilteredElementCollector")
    print(f"  {r['name']} [{r['type']}]")
    print(f"  {r['summary'][:150]}")

asyncio.run(main())
