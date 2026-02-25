# -*- coding: utf-8 -*-
"""CPI Etap 5.1: Test on real VOR data from ZhK Muza (12 masonry positions)."""

import sys
import os
import json
import time

# Fix encoding for Windows console
os.environ["PYTHONIOENCODING"] = "utf-8"
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, r"C:\Users\kuklev.d.s\clawd\projects\cpi")

from orchestrator import CPIOrchestrator
from reporter import CPIReporter

print("[TEST] Loading VOR data...", flush=True)
with open(r"C:\Users\kuklev.d.s\clawd\tenders\muza_etap1\kladka\01_vor_raw.json", "r", encoding="utf-8") as f:
    vor = json.load(f)

print(f"[TEST] VOR loaded: {vor['total_count']} positions", flush=True)

# Initialize CPI
print("[TEST] Initializing CPI orchestrator...", flush=True)
cpi = CPIOrchestrator()

# Build items list
items = []
for p in vor["positions"]:
    items.append({
        "name": p["name"],
        "unit": p["unit"],
        "quantity": p.get("volume", 0),
    })

print(f"[TEST] Starting batch pricing of {len(items)} positions...", flush=True)
t0 = time.time()

# Price batch
results = cpi.price_batch(items)

elapsed = time.time() - t0
print(f"[TEST] Batch pricing done in {elapsed:.1f}s", flush=True)

# Generate reports
reporter = CPIReporter()

# Detailed markdown
detailed = reporter.to_detailed_markdown(results, title="ZhK Muza - Kladka (12 positions)")
print("", flush=True)
print(detailed, flush=True)

# Save detailed report
out_path = r"C:\Users\kuklev.d.s\clawd\projects\cpi\etap5_muza_results.md"
with open(out_path, "w", encoding="utf-8") as f:
    f.write(detailed)
print(f"[TEST] Report saved to {out_path}", flush=True)

# Save JSON results for analysis
json_path = r"C:\Users\kuklev.d.s\clawd\projects\cpi\etap5_muza_results.json"
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(json.loads(reporter.to_json(results)), f, ensure_ascii=False, indent=2)
print(f"[TEST] JSON saved to {json_path}", flush=True)

# Summary
print("", flush=True)
print("[SUMMARY] " + reporter.summary(results), flush=True)
print(f"[SUMMARY] Total elapsed: {elapsed:.1f}s", flush=True)

cpi.close()
print("[TEST] Done.", flush=True)
