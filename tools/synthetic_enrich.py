import json
from pathlib import Path

SRC  = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_final.json"
DEST = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\02_vor_enriched.json"

with open(SRC, encoding="utf-8") as f:
    data = json.load(f)

def enrich(p):
    name = p.get("name", "").lower()
    t    = p.get("thickness_mm", 0)
    mat  = p.get("material_type", "")

    # --- Zone ---
    if "мест общего" in name or "моп" in name or " моп" in name or "(моп" in name:
        zone = "МОП"
    elif "квартир" in name:
        zone = "квартиры"
    elif "шахт" in name:
        zone = "шахты"
    elif "техническ" in name or "ук" in name or "(ук)" in name:
        zone = "технические помещения"
    else:
        zone = "МОП"   # большинство позиций — МОП по умолчанию

    # --- Wall type ---
    if "наружн" in name or "наружная" in name:
        wall_type = "наружная"
    elif "межквартирн" in name:
        wall_type = "межквартирная"
    elif "перегородк" in name:
        wall_type = "перегородка"
    elif "шахт" in name:
        wall_type = "шахта"
    elif "внутренн" in name:
        wall_type = "внутренняя"
    else:
        wall_type = "перегородка"

    # --- Notes from name ---
    notes = []
    if "ei 45" in name or "ei45" in name:
        notes.append("огнестойкость EI45")
    if "ei 30" in name or "ei30" in name:
        notes.append("огнестойкость EI30")
    if "к0" in name:
        notes.append("класс пожарной опасности К0")
    if "влагостойк" in name:
        notes.append("влагостойкое исполнение")
    if "зашивка" in name:
        notes.append("зашивка шахт")
    if "кладовых" in name:
        notes.append("высота до перекрытия (кладовые)")
    if "f100" in name:
        notes.append("морозостойкость F100")
    if "дш" in name or "деформационный шов" in name:
        notes.append("деформационный шов")

    p["zone"]      = zone
    p["wall_type"] = wall_type
    p["nb_notes"]  = "; ".join(notes) if notes else ""
    p["enrichment_source"] = "synthetic_from_name"
    return p

enriched = [enrich(p) for p in data["positions"]]

out = {**data, "positions": enriched, "enrichment": "synthetic (NB session expired, extracted from position names)"}
with open(DEST, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)

# Human-readable summary
with open(r"C:\Users\kuklev.d.s\clawd\tools\enriched_summary.txt", "w", encoding="utf-8") as f:
    f.write("02_vor_enriched.json — SYNTHETIC ENRICHMENT\n")
    f.write("="*100 + "\n")
    for p in enriched:
        f.write(
            f"{p['num']:15s} | {p['material_type']:12s} | t={p.get('thickness_mm',0):4}mm"
            f" | v={p['volume']:8.2f} {p['unit']:3s}"
            f" | zone={p['zone']:25s} | type={p['wall_type']:15s} | notes={p['nb_notes']}\n"
        )

print(f"Enriched {len(enriched)} positions -> {DEST}", flush=True)
