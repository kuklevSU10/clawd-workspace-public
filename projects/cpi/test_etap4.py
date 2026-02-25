# -*- coding: utf-8 -*-
"""CPI Etap 4 test: price_single on 5 diverse positions."""
import sys
import os
import json
import time

sys.stdout.reconfigure(encoding="utf-8")

# Add project dir to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from orchestrator import CPIOrchestrator, PositionResult
from reporter import CPIReporter
from dataclasses import asdict

def main():
    print("=" * 60, flush=True)
    print("CPI Etap 4 Test: price_single on 5 positions", flush=True)
    print("=" * 60, flush=True)

    orch = CPIOrchestrator()
    reporter = CPIReporter()

    # 5 diverse test positions
    test_positions = [
        {
            "name": "Кладка стен толщиной 510мм из блоков КСЦ-190",
            "unit": "м3",
            "category": "masonry",
        },
        {
            "name": "Бетонирование монолитных стен толщиной 200мм",
            "unit": "м3",
            "category": "monolith",
        },
        {
            "name": "Утепление фасада минераловатными плитами 150мм",
            "unit": "м2",
            "category": "facade",
        },
        {
            "name": "Монтаж воздуховодов из оцинкованной стали",
            "unit": "м2",
            "category": "hvac",
        },
        {
            "name": "Прокладка кабеля ВВГнг 3х2.5 в гофре",
            "unit": "м",
            "category": "electrical",
        },
    ]

    results = []
    for i, tp in enumerate(test_positions):
        print(f"\n--- Position {i+1}/{len(test_positions)}: {tp['category']} ---",
              flush=True)
        print(f"  Name: {tp['name']}", flush=True)
        print(f"  Unit: {tp['unit']}", flush=True)

        t0 = time.time()
        pr = orch.price_single(tp["name"], tp["unit"])
        elapsed = time.time() - t0

        print(f"  Price: {pr.total_price:.0f} rub/{pr.unit}", flush=True)
        print(f"  Labour: {pr.labour_cost:.0f}, Material: {pr.main_material_cost:.0f}, "
              f"Secondary: {pr.secondary_materials_cost:.0f}", flush=True)
        print(f"  Method: {pr.method}", flush=True)
        print(f"  Confidence: {pr.confidence:.2f}, Color: {pr.color}", flush=True)
        print(f"  Historical: median={pr.historical_median:.0f}, "
              f"range={pr.historical_range}, n={pr.historical_count}", flush=True)
        print(f"  Deviation: {pr.deviation_pct:+.1f}%", flush=True)
        print(f"  Flags: {pr.flags}", flush=True)
        print(f"  Warnings: {pr.warnings}", flush=True)
        print(f"  Elapsed: {elapsed*1000:.0f}ms", flush=True)

        # Store with category
        pr.index = i + 1
        rd = asdict(pr)
        rd["category"] = tp["category"]
        results.append(rd)

    # Save raw JSON
    json_path = os.path.join(os.path.dirname(__file__), "etap4_test_data.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=str)
    print(f"\nRaw data saved to {json_path}", flush=True)

    # Generate reports
    print("\n" + "=" * 60, flush=True)
    print("COMPACT REPORT:", flush=True)
    print("=" * 60, flush=True)
    compact = reporter.to_markdown(results, "Etap 4 Test (5 positions)")
    print(compact, flush=True)

    print("\n" + "=" * 60, flush=True)
    print("SUMMARY:", flush=True)
    print("=" * 60, flush=True)
    print(reporter.summary(results), flush=True)

    # Close
    orch.close()
    print("\n[TEST] Done.", flush=True)

if __name__ == "__main__":
    main()
