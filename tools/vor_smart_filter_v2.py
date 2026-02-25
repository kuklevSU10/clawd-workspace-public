import json

RAW = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_raw.json"
OUT_JSON = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\01_vor_final.json"
OUT_TXT  = r"C:\Users\kuklev.d.s\clawd\tools\vor_smart_result_v2.txt"

# ─── ТОЧНЫЕ КЛАДОЧНЫЕ КЛЮЧИ (от kladka-expert SKILL.md) ──────────────────
# Каждый ключ — однозначно строительная кладка, не оборудование
MASONRY_KW = [
    # Кирпич
    "кирпич", "кирпичн",
    "кирпичная кладка", "кладка из кирпича",
    "перегородки из кирпича",

    # Газобетон / ячеистый бетон
    "ячеистого бетона", "ячеистый бетон",
    "газобетонный блок", "газобетонных блоков", "газобетон", "газобетонный",
    "ytong", "bonolit", "hebel",     # бренды ГСБ
    "d400", "d500", "d600", "d700",  # марки ГСБ

    # КСЦ / Силикат
    "ксц", "кср",
    "силикатный", "силикатн",
    "бетонный камень",               # КСЦ (КСР-ПР-39...)
    "полнотелый влагостойкий блок",  # силикат 80мм

    # ПГП
    "пгп", "пазогребн",

    # Общие кладочные термины
    "кладка стен", "кладка наружных", "кладка внутренних",
    "устройство кладки",
    "кладка перегородок", "кладка из блоков",

    # Шахты из ГСБ
    "шахты  (газобетон",  # с двумя пробелами как в реальном ВОР
    "шахты (газобетон",
]

# ─── СТОП-СЛОВА — если есть хоть одно, выкидываем ─────────────────────────
STOP_KW = [
    # электро / автоматика
    "наружный блок",
    "блок питания",
    "блок управления",
    "блок коммутации",
    "блок бесперебойного",
    "блок аккумуляторн",
    "блок индикации",
    "блок реле",
    "блок оповещения",
    "лифтовой блок",
    "системный блок",
    "базовый блок",
    "блок евророзет",
    "электронный блок",
    "управляемый коммутатор",

    # лифты / подъёмники
    "лифт",
    "подъемник",

    # кондиционирование (LG Multi)
    "lg multi",
    "lg multi v",
    "arum",

    # кровля и основание
    "монолитн",
    "уклонообразующ",
    "керамзит",
    "кровельн",
    "покрытие тип к",
    "металлическое покрытие шахты",

    # строительство / не кладка
    "устройство основания",
    "песок строительный",
    "стяжк",
    "остекление",
    "крышки шахт",

    # слаботочка / пожарная
    "щит ак",
    "щит с монтажной",
    "извещатель",
    "сигнализат",

    # прочее оборудование
    "монтаж блока питания",
    "pc в сборе", "пк в сборе",
    "системный",
]

with open(RAW, encoding="utf-8") as f:
    data = json.load(f)

all_pos = data["positions"]
print(f"Total raw: {len(all_pos)}", flush=True)

keep = []
skip_stop = []
skip_no_key = []

for p in all_pos:
    name_low = p.get("name", "").lower()

    # 1. Стоп-слово → пропускаем (даже если есть кладочный ключ)
    has_stop = any(sw.lower() in name_low for sw in STOP_KW)
    if has_stop:
        skip_stop.append(p)
        continue

    # 2. Кладочный ключ → берём
    has_key = any(kw.lower() in name_low for kw in MASONRY_KW)
    if has_key:
        keep.append(p)
    else:
        skip_no_key.append(p)

print(f"KEEP: {len(keep)}  STOP: {len(skip_stop)}  NO_KEY: {len(skip_no_key)}", flush=True)

# ─── Сохраняем JSON ────────────────────────────────────────────────────────
result = {**data, "filter_method": "smart_v2: precise masonry KW + stop", "positions": keep}
with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

# ─── Читаемый отчёт ────────────────────────────────────────────────────────
with open(OUT_TXT, "w", encoding="utf-8") as f:
    f.write(f"КЛАДОЧНЫЕ ПОЗИЦИИ: {len(keep)}\n")
    f.write("="*100 + "\n")
    total = 0.0
    for p in keep:
        num  = p.get("num", "").strip()
        mat  = p.get("material_type", "неизвестно")
        t    = p.get("thickness_mm", 0)
        vol  = p.get("volume", 0)
        name = p.get("name", "")[:90]
        total += vol
        f.write(f"{num:20s} | {mat:12s} | t={t:4}мм | v={vol:8.2f} м2 | {name}\n")
    f.write(f"\nИТОГО: {total:.2f} м2\n\n")
    f.write(f"Rejected by stop: {len(skip_stop)}\n")
    f.write(f"Rejected no_key: {len(skip_no_key)}\n")

print("Done. See vor_smart_result_v2.txt", flush=True)
