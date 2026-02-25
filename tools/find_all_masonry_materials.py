import duckdb

DB = r"C:\Users\kuklev.d.s\clawd\tools\prices.duckdb"
con = duckdb.connect(DB)

print("ВСЕ МАТЕРИАЛЫ связанные с кладкой (work_composition):")
print("="*70)

# Ищем все материалы из составов кладочных работ
mats = con.execute("""
    SELECT DISTINCT wc.material_name, wc.material_unit, mp.median_price, COUNT(*) as cnt
    FROM work_composition wc
    LEFT JOIN material_prices mp ON wc.material_name = mp.material_name
    WHERE (
        LOWER(wc.work_name) LIKE '%кладк%' OR
        LOWER(wc.work_name) LIKE '%перегородк%' OR
        LOWER(wc.work_name) LIKE '%кирпич%' OR
        LOWER(wc.work_name) LIKE '%газосиликат%' OR
        LOWER(wc.work_name) LIKE '%пазогребн%' OR
        LOWER(wc.work_name) LIKE '%легкобетон%' OR
        LOWER(wc.work_name) LIKE '%блок%стен%'
    )
    GROUP BY wc.material_name, wc.material_unit, mp.median_price
    ORDER BY cnt DESC
""").fetchall()

print(f"Найдено уникальных материалов: {len(mats)}\n")

categories = {
    "ОСНОВНОЙ (кирпич/блоки)": [],
    "РАСТВОРЫ/КЛЕИ": [],
    "АРМИРОВАНИЕ (сетки, арматура)": [],
    "КРЕПЁЖ (дюбели, анкера, саморезы)": [],
    "ПРИМЫКАНИЯ (уголки, закладные, скобы)": [],
    "ИЗОЛЯЦИЯ (гидро, тепло, звуко)": [],
    "ЛЕНТЫ/ПРОКЛАДКИ": [],
    "ПРОЧЕЕ": []
}

for m in mats:
    name, unit, price, cnt = m
    name_lower = name.lower()
    price = price or 0
    
    if any(kw in name_lower for kw in ['кирпич', 'блок', 'газосиликат', 'пазогребн', 'камень перегород', 'керамзит', 'пгп']):
        cat = "ОСНОВНОЙ (кирпич/блоки)"
    elif any(kw in name_lower for kw in ['раствор', 'смесь', 'клей', 'цемент']):
        cat = "РАСТВОРЫ/КЛЕИ"
    elif any(kw in name_lower for kw in ['сетка', 'армат', 'базальт', 'стеклопласт', 'проволок']):
        cat = "АРМИРОВАНИЕ (сетки, арматура)"
    elif any(kw in name_lower for kw in ['дюбель', 'анкер', 'саморез', 'гвозд', 'шуруп', 'винт', 'болт']):
        cat = "КРЕПЁЖ (дюбели, анкера, саморезы)"
    elif any(kw in name_lower for kw in ['уголок', 'закладн', 'скоба', 'пластин', 'связь', 'кронштейн']):
        cat = "ПРИМЫКАНИЯ (уголки, закладные, скобы)"
    elif any(kw in name_lower for kw in ['гидроизол', 'минплит', 'утеплит', 'пена', 'герметик', 'мастик', 'изол']):
        cat = "ИЗОЛЯЦИЯ (гидро, тепло, звуко)"
    elif any(kw in name_lower for kw in ['лента', 'прокладк', 'шнур', 'уплотнит']):
        cat = "ЛЕНТЫ/ПРОКЛАДКИ"
    else:
        cat = "ПРОЧЕЕ"
    
    categories[cat].append((name, unit, price, cnt))

for cat_name, items in categories.items():
    if not items:
        continue
    print(f"\n{cat_name} ({len(items)} позиций):")
    print("-"*70)
    for name, unit, price, cnt in sorted(items, key=lambda x: -x[3])[:15]:
        print(f"  {cnt:3d}x | {price:>8,.0f} {unit:8s} | {name[:45]}")

con.close()
