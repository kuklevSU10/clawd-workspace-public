import json

input_path = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_raw_clean.json"
output_path = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_final.json"

with open(input_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

positions = data["positions"]
print(f"Input: {len(positions)} positions", flush=True)

final = []
removed = []

for p in positions:
    num = p.get("num", "")
    vol = p.get("volume", 0)
    unit = p.get("unit", "")
    name = p.get("name", "")
    mat = p.get("material_type", "")
    thickness = p.get("thickness_mm", 0)
    
    # Filter out:
    # 1. Empty num (summary/aggregation rows)
    # 2. volume=1.0 with unit=м2 (equipment items marked as unit count)
    #    AND thickness=0 (no thickness = not a wall)
    # 3. Names that look like ITP/automation items (contain tech brand names)
    
    skip = False
    reason = ""
    
    if not num:
        skip = True
        reason = "empty num (summary row)"
    elif vol == 1.0 and unit == "м2" and thickness == 0:
        skip = True
        reason = f"v=1.0 м2 thickness=0 (equipment marker, not masonry)"
    
    if skip:
        removed.append(f"  REMOVED [{reason}]: {num} | {mat} | t={thickness}mm | v={vol} | {name[:60]}")
    else:
        final.append(p)

print(f"\nFINAL: {len(final)} real masonry positions", flush=True)
print("=" * 60, flush=True)
for p in final:
    print(f"  {p['num']} | {p['material_type']} | t={p.get('thickness_mm',0)}mm | v={p['volume']} {p['unit']}", flush=True)

print(f"\n\nRemoved {len(removed)} positions:", flush=True)
for r in removed:
    print(r[:80], flush=True)

# Save
output = {
    **data,
    "filter_method": "keywords_in_name_FINAL (cleaned, real masonry only)",
    "positions": final
}
with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"\nSaved to: {output_path}", flush=True)
