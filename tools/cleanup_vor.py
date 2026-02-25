import json
import sys

input_path = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_raw.json"
output_path = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_raw_clean.json"

with open(input_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

all_positions = data.get("positions", [])
print(f"Total positions in file: {len(all_positions)}", flush=True)

# Filter: keep only positions with known material_type
good = [p for p in all_positions if p.get("material_type", "неизвестно") != "неизвестно"]
print(f"Positions with known material: {len(good)}", flush=True)

for p in good:
    name_safe = p['name'][:70].encode('cp1251', errors='replace').decode('cp1251')
    print(f"  {p['num']} | {p['material_type']} | t={p.get('thickness_mm',0)}mm | v={p['volume']} {p['unit']} | {name_safe}", flush=True)

# Build clean output
clean_data = {
    "tender": data["tender"],
    "section": data["section"],
    "parsed_at": data["parsed_at"],
    "spreadsheet_id": data["spreadsheet_id"],
    "sheet": data["sheet"],
    "filter_method": "keywords_in_name_ONLY (cleaned from 1946 -> known_material)",
    "positions": good
}

with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(clean_data, f, ensure_ascii=False, indent=2)

print(f"\nSaved {len(good)} positions to: {output_path}", flush=True)
