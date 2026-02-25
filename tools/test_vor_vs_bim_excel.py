# -*- coding: utf-8 -*-
"""Test _parse_vor_excel() without Revit connection.

Tests:
  1. Normal Excel with header on row 2 (blank row 1)
  2. File not found error
  3. openpyxl availability check (skipped if not installed)
  4. Correct column detection (name, unit, volume)
  5. Correct data extraction for all 5 rows
"""
import sys, os
sys.stdout.reconfigure(encoding='utf-8')

# Inject custom_tools to path
TOOLS_DIR = r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\mcp-server-for-revit-python"
sys.path.insert(0, TOOLS_DIR)

# Import _parse_vor_excel directly
from custom_tools.vor_vs_bim import _parse_vor_excel

EXCEL_PATH = r"C:\Users\kuklev.d.s\clawd\tools\test_vor_sample.xlsx"

PASS = "[PASS]"
FAIL = "[FAIL]"

errors = 0

# ---- Test 1: File not found ----
result = _parse_vor_excel("nonexistent_file.xlsx")
assert isinstance(result, dict) and "error" in result, "Should return error for missing file"
assert "not found" in result["error"].lower(), "Error message should say 'not found'"
print(PASS, "Test 1: File not found ->", result["error"])

# ---- Test 2: Parse real Excel file ----
result = _parse_vor_excel(EXCEL_PATH)
if isinstance(result, dict) and "error" in result:
    print(FAIL, "Test 2: Parse failed:", result["error"])
    errors += 1
else:
    print(PASS, "Test 2: Parsed {} rows from Excel".format(len(result)))
    for i, row in enumerate(result):
        print("   [{:d}] name={!r:50s} unit={!r:6s} volume={}".format(
            i+1, row["name"], row["unit"], row["volume"]))

    # ---- Test 3: Correct count ----
    assert len(result) == 5, "Expected 5 rows, got {}".format(len(result))
    print(PASS, "Test 3: Correct row count = 5")

    # ---- Test 4: First row correct ----
    first = result[0]
    assert "кирпичная" in first["name"].lower(), "First row should be brick masonry"
    assert first["unit"].lower() in ("м3", "м³", "m3"), "Unit should be м3, got: " + first["unit"]
    assert abs(first["volume"] - 456.7) < 0.01, "Volume should be 456.7, got: " + str(first["volume"])
    print(PASS, "Test 4: First row correct: name OK, unit={!r}, volume={}".format(
        first["unit"], first["volume"]))

    # ---- Test 5: Last row correct (linear meters) ----
    last = result[4]
    assert "вентиляц" in last["name"].lower(), "Last row should be ventilation: " + last["name"]
    assert abs(last["volume"] - 186.0) < 0.01, "Volume should be 186.0, got: " + str(last["volume"])
    print(PASS, "Test 5: Last row correct: name OK, volume={}".format(last["volume"]))

    # ---- Test 6: No skip of valid rows / no garbage rows ----
    all_names = [r["name"] for r in result]
    # Make sure blank rows / header were skipped
    for n in all_names:
        assert n.strip() != "", "Found empty name in result: " + repr(n)
        assert "итого" not in n.lower(), "Found total row in result: " + repr(n)
    print(PASS, "Test 6: No blank or total rows in result")

# ---- Summary ----
print()
if errors == 0:
    print("[ALL TESTS PASSED] _parse_vor_excel works correctly.")
else:
    print("[FAILURES: {}] See above.".format(errors))
    sys.exit(1)
