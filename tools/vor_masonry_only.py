import json

with open(r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_raw_clean.json", 'r', encoding='utf-8') as f:
    data = json.load(f)

positions = data["positions"]
output_path = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_final.json"

masonry = []
rejected = []

# Stop sections (by num prefix): monolith, electrical
bad_prefixes = ("1.14.", "1.15.", "3.", "4.", "5.")
# Also reject empty num
# Only keep 1.1.x.x and 1.12.x.x (masonry/partition sections)

for p in positions:
    num = p.get("num", "")
    name = p.get("name", "")
    
    if not num:
        rejected.append(("empty_num", p))
        continue
    
    # Reject known bad sections
    is_bad = any(num.startswith(pfx) for pfx in bad_prefixes)
    if is_bad:
        rejected.append(("bad_section", p))
        continue
    
    # Additional stop words in name (just to be safe)
    stopwords = ["монолитных", "монолитный", "ж/б стен", "щит АК", "щит с монтажной"]
    has_stop = any(sw.lower() in name.lower() for sw in stopwords)
    if has_stop:
        rejected.append(("stopword", p))
        continue
    
    masonry.append(p)

# Write result file
result = {
    **data,
    "filter_method": "FINAL: masonry/partition ONLY (1.1.x, 1.12.x, no monolith, no electrical)",
    "positions": masonry
}

with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

# Write human-readable summary
with open(r"C:\Users\kuklev.d.s\clawd\tools\vor_masonry_summary.txt", 'w', encoding='utf-8') as f:
    f.write(f"MASONRY POSITIONS: {len(masonry)}\n")
    f.write("="*80 + "\n")
    total_vol_by_mat = {}
    for p in masonry:
        mat = p["material_type"]
        vol = p["volume"]
        thick = p.get("thickness_mm", 0)
        total_vol_by_mat.setdefault(mat, 0)
        total_vol_by_mat[mat] += vol
        f.write(f"{p['num']} | {mat} | t={thick}mm | v={vol} м2 | {p['name'][:80]}\n")
    
    f.write("\n" + "="*80 + "\n")
    f.write("BY MATERIAL:\n")
    for mat, vol in sorted(total_vol_by_mat.items(), key=lambda x: -x[1]):
        f.write(f"  {mat}: {vol:.2f} м2\n")
    
    f.write(f"\nREJECTED: {len(rejected)}\n")
    f.write("="*80 + "\n")
    for reason, p in rejected:
        f.write(f"  [{reason}] {p.get('num','')} | {p.get('material_type','')} | {p.get('name','')[:60]}\n")

print(f"FINAL: {len(masonry)} masonry positions saved.", flush=True)
print(f"Rejected: {len(rejected)}", flush=True)
