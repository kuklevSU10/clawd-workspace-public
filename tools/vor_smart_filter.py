import json, re

RAW = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_raw.json"
OUT_JSON = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_final.json"
OUT_TXT  = r"C:\Users\kuklev.d.s\clawd\tools\vor_smart_result.txt"

# ─── КЛАДОЧНЫЕ ключи (хотя бы одно слово = кандидат) ───────────────────────
MASONRY_KW = [
    "газобетон", "gsb", "гсб", "ячеистый бетон", "d400", "d500", "d600", "d700",
    "кирпич", "кирпичн",
    "ксц", "кср", "силикатный", "силикатн",
    "блок", "газоблок",
    "pgp", "пгп", "пазогребн",
    "перегородк",
    "шахт",                      # стены шахт
    "ГОСТ 31360", "ГОСТ 379",    # стандарты на кладочные изделия
    "EI 45", "EI 30",            # огнестойкость кладки
]

# ─── СТОП-СЛОВА — если есть, позиция точно НЕ кладка ──────────────────────
STOP_KW = [
    "монолитн",
    "уклонообразующ",
    "керамзит",        # кровля / засыпка
    "щит ак", "щит с монт", "шкаф", "панел управл",   # электрощиты
    "устройство основания", "песок строительный",       # основание/грунт
    "кровельн", "мембран",
    "фасадн",
    "гипсокартон", "гкл",
    "тротуарн", "дорожн",
    "стяжк",
    "монолитного ж/б", "ж/б стен",
    "воздуховод", "трубопровод", "вентиляц",           # ОВ/ВК
    "электросн", "кабел", "лоток",                     # электро
    "водопровод", "канализац",
]

with open(RAW, encoding="utf-8") as f:
    data = json.load(f)

all_pos = data["positions"]
print(f"Total raw: {len(all_pos)}", flush=True)

keep = []
skip = []

for p in all_pos:
    name_low = p.get("name", "").lower()
    num  = p.get("num", "")

    # 1. Стоп-слово → сразу прочь
    has_stop = any(sw.lower() in name_low for sw in STOP_KW)
    if has_stop:
        skip.append(("STOP", num, p["name"][:80]))
        continue

    # 2. Кладочное ключевое слово → берём
    has_key = any(kw.lower() in name_low for kw in MASONRY_KW)
    if has_key:
        keep.append(p)
    else:
        skip.append(("NO_KEY", num, p["name"][:80]))

print(f"KEEP: {len(keep)}  SKIP: {len(skip)}", flush=True)

# ─── Сохраняем JSON ────────────────────────────────────────────────────────
result = {
    **data,
    "filter_method": "smart_name_filter v2 (masonry KW + stopwords)",
    "positions": keep
}
with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

# ─── Сохраняем читаемый отчёт ──────────────────────────────────────────────
with open(OUT_TXT, "w", encoding="utf-8") as f:
    f.write(f"КЛАДОЧНЫЕ ПОЗИЦИИ: {len(keep)}\n")
    f.write("="*100 + "\n")
    total = 0.0
    for p in keep:
        vol = p.get("volume", 0)
        total += vol
        f.write(
            f"{p.get('num','?'):20s} | {p.get('material_type','?'):12s} | "
            f"t={p.get('thickness_mm',0):4}мм | v={vol:8.2f} м2 | {p['name'][:80]}\n"
        )
    f.write(f"\nИТОГО: {total:.2f} м2\n")

print("Done. See vor_smart_result.txt", flush=True)
