import json

with open(r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_raw_clean.json", 'r', encoding='utf-8') as f:
    data = json.load(f)

output_path = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_final.json"

positions = data["positions"]
masonry = []
rejected = []

# STOP WORDS in name — not masonry
stop_name = [
    "монолитных", "монолитный", "ж/б стен",  # concrete frame
    "щит ак", "щит с монтажной",               # electrical panels
    "уклонообразующий", "кровельный", "керамзит",  # roof layers
    "устройство основания", "песок строительный",  # foundation/base
]

# STOP SECTIONS — by code prefix
bad_prefixes = ("1.14.", "1.15.", "3.", "4.", "5.")

for p in positions:
    num = p.get("num", "")
    name = p.get("name", "").lower()
    
    if not num:
        rejected.append(("empty_num", p))
        continue
    
    if any(num.startswith(pfx) for pfx in bad_prefixes):
        rejected.append(("bad_section_code", p))
        continue
    
    has_stop = any(sw.lower() in name for sw in stop_name)
    if has_stop:
        rejected.append(("stop_name", p))
        continue
    
    masonry.append(p)

# Save
result = {
    **data,
    "filter_method": "TRUE MASONRY ONLY — walls+partitions, no monolith/roof/electrical/foundation",
    "positions": masonry
}

with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

# Summary
with open(r"C:\Users\kuklev.d.s\clawd\tools\true_masonry_summary.txt", 'w', encoding='utf-8') as f:
    f.write(f"TRUE MASONRY POSITIONS: {len(masonry)}\n")
    f.write("="*80 + "\n")
    total_m2 = 0
    for p in masonry:
        vol = p["volume"]
        total_m2 += vol
        f.write(f"{p['num']} | {p['material_type']} | t={p.get('thickness_mm',0)}mm | v={vol} м2\n")
        f.write(f"  NAME: {p['name'][:100]}\n\n")
    f.write(f"\nTOTAL AREA: {total_m2:.2f} м2\n")
    f.write(f"Rejected: {len(rejected)}\n")

print(f"TRUE MASONRY: {len(masonry)} positions saved -> {output_path}", flush=True)
