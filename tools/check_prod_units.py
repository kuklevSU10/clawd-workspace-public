import json
from collections import Counter

PROD = r"C:\Users\kuklev.d.s\clawd\tenders\muza_etap1\kladka\01_vor_raw.json"
OUT  = r"C:\Users\kuklev.d.s\clawd\tools\prod_units_result.txt"

with open(PROD, encoding="utf-8") as f:
    data = json.load(f)

positions = data["positions"]

with open(OUT, "w", encoding="utf-8") as f:
    unit_counts = Counter(p.get("unit","?") for p in positions)
    f.write(f"Total positions: {len(positions)}\n")
    f.write("Units distribution:\n")
    for u, cnt in unit_counts.most_common():
        f.write(f"  '{u}': {cnt}\n")
    
    f.write("\n=== ALL POSITIONS (num | unit | volume | name) ===\n")
    for p in positions:
        f.write(
            f"  {p.get('num',''):15s} | unit={p.get('unit',''):6s} | "
            f"vol={p.get('volume',0):10.3f} | mat={p.get('material_type','?'):12s} | "
            f"{p.get('name','')[:70]}\n"
        )

print("Done -> prod_units_result.txt", flush=True)
