import json
from collections import Counter

RAW = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_raw.json"
FINAL = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_final.json"
OUT = r"C:\Users\kuklev.d.s\clawd\tools\check_units_result.txt"

with open(RAW, encoding="utf-8") as f:
    raw_data = json.load(f)
with open(FINAL, encoding="utf-8") as f:
    final_data = json.load(f)

KW = ["ячеистого бетона", "газобетон", "кирпич", "ксц", "кср", "бетонный камень", "силикатный", "пгп", "перегородк"]

with open(OUT, "w", encoding="utf-8") as f:
    f.write("=== FINAL (12 positions) ===\n")
    for p in final_data["positions"]:
        f.write(f"  {p['num']:15s} | unit={p.get('unit','?'):6s} | vol={p['volume']:10.3f} | {p['name'][:80]}\n")

    f.write("\n=== RAW — all unique units ===\n")
    unit_counts = Counter(p.get("unit","?") for p in raw_data["positions"])
    for unit, cnt in unit_counts.most_common():
        f.write(f"  '{unit}': {cnt}\n")

    f.write("\n=== RAW — masonry keywords in NON-m2 units ===\n")
    for p in raw_data["positions"]:
        unit = p.get("unit", "")
        name = p.get("name", "").lower()
        has_kw = any(k.lower() in name for k in KW)
        if has_kw and unit not in ("м2",):
            f.write(f"  {p.get('num',''):15s} | unit={unit:8s} | vol={p.get('volume',0):10.3f} | {p['name'][:80]}\n")

    f.write("\n=== RAW — ALL masonry positions (any unit) ===\n")
    for p in raw_data["positions"]:
        name = p.get("name", "").lower()
        has_kw = any(k.lower() in name for k in KW)
        stop = any(s in name for s in ["наружный блок","блок питания","монолитн","лифт","щит","кровельн","остекление","уклонообразующ"])
        if has_kw and not stop:
            f.write(f"  {p.get('num',''):15s} | unit={p.get('unit',''):6s} | vol={p.get('volume',0):10.3f} | {p['name'][:80]}\n")

print("Written to check_units_result.txt", flush=True)
