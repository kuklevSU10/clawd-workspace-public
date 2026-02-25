# -*- coding: utf-8 -*-
"""Etap 3 test: run PriceCalculator + HistoricalValidator on 20 positions.

Reads decompositions from cache, runs full pipeline, writes results.
"""
import json
import sqlite3
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
CPI_DIR = Path(__file__).resolve().parent

# Add project to path
sys.path.insert(0, str(CPI_DIR))

from material_search import MaterialSearch
from norm_search import NormSearch
from labour_search import LabourSearch
from calculator import PriceCalculator
from validator import HistoricalValidator


def load_test_data():
    """Load etap2 test data with decompositions from cache."""
    test_file = CPI_DIR / "etap2_test_data.json"
    with open(test_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Load decompositions from cache
    cache_db = DATA_DIR / "cpi_cache.db"
    conn = sqlite3.connect(str(cache_db))
    cache_rows = conn.execute(
        "SELECT original, decomposition FROM decomposition_cache"
    ).fetchall()
    conn.close()

    cache = {}
    for orig, dec_json in cache_rows:
        cache[orig.strip().lower()[:80]] = json.loads(dec_json)

    # Match test items to cached decompositions
    items = []
    for r in data["results"]:
        orig = r["original"].strip()
        key = orig.lower()[:80]
        decomp = cache.get(key)
        if not decomp:
            # Try fuzzy match
            for ck, cv in cache.items():
                if key[:40] in ck or ck[:40] in key:
                    decomp = cv
                    break
        if decomp:
            items.append({
                "idx": r["idx"],
                "original": orig,
                "unit": r["unit"],
                "section": r["section"],
                "decomposition": decomp,
            })
        else:
            print(f"[WARN] No decomposition for #{r['idx']}: {orig[:60]}", flush=True)

    return items


def run_test():
    """Run full pipeline on test data."""
    print("[TEST] Loading databases...", flush=True)
    mat_search = MaterialSearch(str(DATA_DIR / "materials.db"))
    norm_search = NormSearch(str(DATA_DIR / "m29.db"))
    labour_search = LabourSearch(str(DATA_DIR / "avr.db"))

    calculator = PriceCalculator(mat_search, norm_search, labour_search)
    validator = HistoricalValidator(labour_search)

    print("[TEST] Loading test data...", flush=True)
    items = load_test_data()
    print(f"[TEST] Loaded {len(items)} items with decompositions", flush=True)

    results = []
    t0 = time.time()

    for item in items:
        idx = item["idx"]
        orig = item["original"][:60]
        decomp = item["decomposition"]
        print(f"[TEST] #{idx}: {orig}...", flush=True)

        try:
            breakdown = calculator.calculate(decomp)
            validation = validator.validate(breakdown, decomp)

            results.append({
                "idx": idx,
                "original": item["original"],
                "unit": item["unit"],
                "section": item["section"],
                "method": breakdown.method,
                "total_price": round(breakdown.total_price, 2),
                "labour_cost": round(breakdown.labour_cost, 2),
                "main_material_cost": round(breakdown.main_material_cost, 2),
                "secondary_materials_cost": round(breakdown.secondary_materials_cost, 2),
                "materials_count": len(breakdown.materials_detail),
                "calc_confidence": round(breakdown.confidence, 3),
                "calc_warnings": breakdown.warnings,
                "hist_median": round(validation.historical_median, 2),
                "hist_range": (
                    round(validation.historical_range[0], 2),
                    round(validation.historical_range[1], 2),
                ),
                "hist_count": validation.historical_count,
                "deviation_pct": round(validation.deviation_pct, 1),
                "val_confidence": round(validation.confidence, 3),
                "color": validation.color,
                "flags": validation.flags,
                "is_valid": validation.is_valid,
            })

            print(
                f"  -> {breakdown.method}: "
                f"{breakdown.total_price:.0f} {item['unit']} "
                f"(L={breakdown.labour_cost:.0f} "
                f"M={breakdown.main_material_cost:.0f} "
                f"S={breakdown.secondary_materials_cost:.0f}) "
                f"| {validation.color.upper()} "
                f"conf={validation.confidence:.2f} "
                f"dev={validation.deviation_pct:+.1f}%",
                flush=True,
            )
        except Exception as e:
            print(f"  -> ERROR: {e}", flush=True)
            results.append({
                "idx": idx,
                "original": item["original"],
                "error": str(e),
            })

    elapsed = time.time() - t0
    print(f"\n[TEST] Done in {elapsed:.2f}s", flush=True)

    # Close connections
    mat_search.close()
    norm_search.close()
    labour_search.close()

    return results, elapsed


def write_results_json(results, elapsed):
    """Write raw JSON results."""
    out = CPI_DIR / "etap3_test_data.json"
    data = {
        "total_time": elapsed,
        "count": len(results),
        "results": results,
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"[TEST] JSON written to {out}", flush=True)


def write_results_md(results):
    """Write markdown table."""
    out = CPI_DIR / "etap3_test_results.md"

    lines = [
        "# CPI Etap 3: Test Results",
        "",
        "| # | Pos | Unit | Method | Total | Labour | Mat | Hist | Dev | Color | Conf | Flags |",
        "|---|-----|------|--------|-------|--------|-----|------|-----|-------|------|-------|",
    ]

    for r in results:
        if "error" in r:
            lines.append(
                f"| {r['idx']} | {r['original'][:25]}... | - | ERROR | - | - | - | - | - | - | - | {r['error'][:30]} |"
            )
            continue

        flags_str = ", ".join(r["flags"]) if r["flags"] else "-"
        lines.append(
            f"| {r['idx']} "
            f"| {r['original'][:25]}... "
            f"| {r['unit']} "
            f"| {r['method'][:10]} "
            f"| {r['total_price']:.0f} "
            f"| {r['labour_cost']:.0f} "
            f"| {r['main_material_cost']:.0f} "
            f"| {r['hist_median']:.0f} "
            f"| {r['deviation_pct']:+.0f}% "
            f"| {r['color'].upper()} "
            f"| {r['val_confidence']:.2f} "
            f"| {flags_str} |"
        )

    lines.append("")

    # Summary stats
    colors = {}
    methods = {}
    for r in results:
        if "error" not in r:
            c = r["color"]
            colors[c] = colors.get(c, 0) + 1
            m = r["method"]
            methods[m] = methods.get(m, 0) + 1

    lines.append("## Summary")
    lines.append("")
    lines.append("### By Color")
    for c in ["green", "yellow", "red", "blue"]:
        lines.append(f"- {c.upper()}: {colors.get(c, 0)}")

    lines.append("")
    lines.append("### By Method")
    for m, cnt in sorted(methods.items(), key=lambda x: -x[1]):
        lines.append(f"- {m}: {cnt}")

    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"[TEST] MD written to {out}", flush=True)


if __name__ == "__main__":
    results, elapsed = run_test()
    write_results_json(results, elapsed)
    write_results_md(results)
    print("[TEST] All done.", flush=True)
