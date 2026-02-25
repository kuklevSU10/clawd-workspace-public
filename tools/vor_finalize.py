import json

SRC  = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_final.json"
DEST = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_final.json"

with open(SRC, encoding="utf-8") as f:
    data = json.load(f)

# Keep only positions WITH a position number (real VOR lines, not BIM aggregations)
real = [p for p in data["positions"] if p.get("num", "").strip()]

# Also update material_type for "неизвестно" based on name keywords
def classify(p):
    # Preserve already-classified positions
    if p.get("material_type", "неизвестно") not in ("неизвестно", ""):
        return p
    name = p.get("name", "").lower()
    # Classification from kladka-expert SKILL.md
    if "d600" in name:
        p["material_type"] = "ГСБ_D600"
    elif "d500" in name:
        p["material_type"] = "ГСБ_D500"
    elif "d400" in name:
        p["material_type"] = "ГСБ_D400"
    elif "ячеистого бетона" in name or "газобетон" in name:
        p["material_type"] = "ГСБ"
    elif "кср" in name or "бетонный камень" in name or "ксц" in name:
        p["material_type"] = "КСЦ"
    elif "силикатн" in name:
        p["material_type"] = "силикат"
    elif "кирпич" in name:
        p["material_type"] = "кирпич"
    elif "пгп" in name or "пазогребн" in name:
        p["material_type"] = "ПГПв"
    elif "полнотелый влагостойкий" in name:
        p["material_type"] = "блок_80"  # уточнить в NB Phase 2
    # Unit stays AS-IS — never convert
    return p

classified = [classify(p) for p in real]

data["positions"] = classified
data["filter_method"] = "FINAL v2: 12 true masonry positions. UNITS AS-IS (no conversion from VOR)."

with open(DEST, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

# Print summary
with open(r"C:\Users\kuklev.d.s\clawd\tools\vor_final_summary.txt", "w", encoding="utf-8") as f:
    f.write("PHASE 1 FINAL — 12 MASONRY POSITIONS\n")
    f.write("="*90 + "\n")
    total = 0.0
    for p in classified:
        vol = p["volume"]
        total += vol
        f.write(
            f"{p['num']:15s} | {p['material_type']:15s} | t={p.get('thickness_mm',0):4}mm"
            f" | v={vol:8.2f} m2 | {p['name'][:70]}\n"
        )
    f.write(f"\nTOTAL: {total:.2f} m2\n")

print(f"Saved {len(classified)} positions. Total: {sum(p['volume'] for p in classified):.2f} m2", flush=True)
