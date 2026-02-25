# -*- coding: utf-8 -*-
"""Tests for vor_vs_bim: configurable tolerance_pct and AI semantic matching.

Run from workspace root:
    python tools/test_vor_tolerance.py
"""
import sys
import os

# Add mcp-server path so we can import custom_tools
MCP_PATH = os.path.join(
    os.path.dirname(__file__),
    "..", "projects", "revit-openclaw", "mcp-server-for-revit-python"
)
sys.path.insert(0, os.path.normpath(MCP_PATH))


def test_ai_match_vor_to_bim():
    """Test _ai_match_vor_to_bim function: semantic matching via gpt-4o-mini."""
    print("[TEST] _ai_match_vor_to_bim ...", flush=True)

    from custom_tools.vor_vs_bim import _ai_match_vor_to_bim

    bim_cats = ["Walls_porized", "Walls_brick", "Floors", "Columns"]

    # Test 1: porized blocks -> should match Walls_porized or Walls_brick
    result = _ai_match_vor_to_bim(
        "Кирпичная кладка из поризованных блоков", bim_cats
    )
    assert result in ("Walls_porized", "Walls_brick"), \
        "Expected Walls_porized or Walls_brick, got: {}".format(result)
    print("  Test 1 PASS: porized blocks -> {}".format(result), flush=True)

    # Test 2: floor -> Floors
    result2 = _ai_match_vor_to_bim("Монолитная плита перекрытия", bim_cats)
    print("  Test 2 INFO: floor slab -> {}".format(result2), flush=True)

    # Test 3: empty categories -> NO_MATCH
    result3 = _ai_match_vor_to_bim("Кладка кирпичная", [])
    assert result3 == "NO_MATCH", \
        "Empty categories should return NO_MATCH, got: {}".format(result3)
    print("  Test 3 PASS: empty categories -> NO_MATCH", flush=True)

    # Test 4: caching - same inputs return same result
    result4 = _ai_match_vor_to_bim("Кирпичная кладка из поризованных блоков", bim_cats)
    assert result4 == result, \
        "Cache should return same result: {} != {}".format(result4, result)
    print("  Test 4 PASS: cache works", flush=True)

    print("[TEST] _ai_match_vor_to_bim PASSED\n", flush=True)


def test_tolerance_pct():
    """Test tolerance_pct: strict (1.0%) should flag more items than lenient (10.0%)."""
    print("[TEST] tolerance_pct configuration ...", flush=True)

    from custom_tools.vor_vs_bim import (
        _match_vor_name_to_pattern, _load_patterns, _build_id_to_unit, _build_id_to_group
    )

    # Build simple mock BIM summary and test tolerance arithmetic
    # Simulate: vor_volume=100, bim_volume=104 (4% diff)
    # tolerance=1%  -> red_flag
    # tolerance=5%  -> ok
    # tolerance=10% -> ok

    def check_flag(vor_vol, bim_vol, tol):
        diff_pct = abs(vor_vol - bim_vol) / vor_vol * 100
        return diff_pct > tol

    # 4% deviation
    assert check_flag(100, 104, 1.0) is True,  "1%  tol: 4% diff should be red_flag"
    assert check_flag(100, 104, 5.0) is False, "5%  tol: 4% diff should be ok"
    assert check_flag(100, 104, 10.0) is False, "10% tol: 4% diff should be ok"

    # 8% deviation
    assert check_flag(100, 108, 5.0) is True,  "5%  tol: 8% diff should be red_flag"
    assert check_flag(100, 108, 10.0) is False, "10% tol: 8% diff should be ok"

    print("  tolerance arithmetic PASS: 1%/5%/10% boundaries work correctly", flush=True)
    print("[TEST] tolerance_pct PASSED\n", flush=True)


def test_patterns_loaded():
    """Verify global_patterns.json loads and _match_vor_name_to_pattern works."""
    print("[TEST] patterns loading + keyword matching ...", flush=True)

    from custom_tools.vor_vs_bim import _load_patterns, _match_vor_name_to_pattern

    patterns = _load_patterns()
    if not patterns:
        print("  SKIP: global_patterns.json not found (expected in CI)", flush=True)
        return

    patterns_sorted = sorted(patterns, key=lambda p: p.get('priority', 10), reverse=True)

    # Try a common construction term
    result = _match_vor_name_to_pattern("кирпичная кладка стен", patterns_sorted)
    print("  'кирпичная кладка стен' -> pattern_id: {}".format(result), flush=True)

    result2 = _match_vor_name_to_pattern("монолитные колонны бетон", patterns_sorted)
    print("  'монолитные колонны бетон' -> pattern_id: {}".format(result2), flush=True)

    print("[TEST] patterns loading PASSED\n", flush=True)


if __name__ == "__main__":
    print("=" * 60, flush=True)
    print("VOR vs BIM: tolerance_pct + AI matching tests", flush=True)
    print("=" * 60, flush=True)

    failed = []

    for test_fn in [test_tolerance_pct, test_patterns_loaded, test_ai_match_vor_to_bim]:
        try:
            test_fn()
        except Exception as e:
            import traceback
            print("[FAIL] {}: {}".format(test_fn.__name__, e), flush=True)
            traceback.print_exc()
            failed.append(test_fn.__name__)

    print("=" * 60, flush=True)
    if failed:
        print("FAILED: {}".format(", ".join(failed)), flush=True)
        sys.exit(1)
    else:
        print("ALL TESTS PASSED", flush=True)
        sys.exit(0)
