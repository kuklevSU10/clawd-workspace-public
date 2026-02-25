# Test Excel parsing directly (no Revit needed)
import sys
sys.path.insert(0, r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\mcp-server-for-revit-python")

from custom_tools.vor_vs_bim import _parse_vor_excel

# Test with our sample file
result = _parse_vor_excel(r"C:\Users\kuklev.d.s\clawd\tools\test_vor_sample.xlsx")
print("Parsed:", type(result), len(result) if isinstance(result, list) else result)
if isinstance(result, list):
    for item in result:
        print(f"  {item['name'][:40]} | {item['unit']} | {item['volume']}")
else:
    print("ERROR:", result)

# Test with non-existent file
err = _parse_vor_excel("nonexistent.xlsx")
print("\nMissing file test:", err.get("error", "NO ERROR?") if isinstance(err, dict) else err)
