"""
Test script for search_sdk dual-backend implementation.
Usage: python revit-docs-mcp/scripts/test_search_sdk.py
"""
import asyncio
import sys
from pathlib import Path

# Fix Windows console encoding
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

sys.path.insert(0, str(Path(__file__).parent.parent))
from tools.search_sdk import search_sdk


def safe(s: str) -> str:
    return s.encode('ascii', errors='replace').decode('ascii')


def print_result(r: dict, idx: int) -> None:
    t = r.get("type", "?")
    name = safe(r.get("name", "?"))
    desc = safe(r.get("description", "")[:120])
    code = r.get("code_example") or ""
    code_preview = safe(code[:100].replace("\n", " "))
    url = r.get("url", "")
    rel = r.get("relevance", 0)
    print(f"  [{idx+1}] ({t}) {name} [rel={rel}]")
    if desc:
        print(f"      desc: {desc}")
    if code_preview:
        print(f"      code: {code_preview}...")
    print(f"      url:  {url}")


async def run_test(query: str, expected_non_empty: bool = True) -> None:
    print(f"\n{'='*60}")
    print(f"QUERY: '{query}'")
    results = await search_sdk(query, limit=5)

    if not results:
        print("  WARNING: empty results!")
        return

    # Check for errors
    errors = [r for r in results if "error" in r]
    good = [r for r in results if "error" not in r]

    if errors:
        print(f"  ERRORS: {errors}")

    print(f"  Results: {len(good)} good, {len(errors)} errors")
    for i, r in enumerate(good):
        print_result(r, i)

    # Check we got results
    api_count = sum(1 for r in good if r.get("type") == "api_class")
    tbc_count = sum(1 for r in good if r.get("type") == "tbc_post")
    print(f"  Summary: {api_count} api_class, {tbc_count} tbc_post")

    if expected_non_empty and not good:
        print("  FAIL: expected results but got none!")
    else:
        print("  PASS")


async def main() -> None:
    print("Testing search_sdk dual-backend...")

    await run_test("FilteredElementCollector")
    await run_test("BuiltInParameter WALL_BASE_CONSTRAINT")
    await run_test("Transaction commit rollback")

    # Edge cases
    await run_test("Wall", expected_non_empty=True)
    await run_test("xyz nonexistent gibberish query 12345", expected_non_empty=False)

    print(f"\n{'='*60}")
    print("All tests complete.")


if __name__ == "__main__":
    asyncio.run(main())
