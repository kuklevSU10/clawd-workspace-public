"""
Полный состав кладочных работ с коэффициентами
"""
import duckdb

DB = r"C:\Users\kuklev.d.s\clawd\tools\prices.duckdb"
con = duckdb.connect(DB)

# Ищем ВСЕ материалы для кладки
print("="*75)
print("  ПОЛНЫЙ СОСТАВ КЛАДОЧНЫХ РАБОТ — ВСЕ РАСХОДНИКИ")
print("="*75)

def get_all_materials(work_like, limit=30):
    return con.execute(f"""
        SELECT 
            wc.material_name, 
            wc.material_unit, 
            wc.median_norm,
            wc.records,
            mp.median_price
        FROM work_composition wc
        LEFT JOIN material_prices mp ON wc.material_name = mp.material_name
        WHERE LOWER(wc.work_name) LIKE '%{work_like}%'
        AND wc.median_norm > 0
        ORDER BY wc.records DESC
        LIMIT {limit}
    """).fetchall()

def analyze_full(title, work_like):
    print(f"\n{'─'*75}")
    print(f"  {title}")
    print(f"{'─'*75}")
    
    mats = get_all_materials(work_like)
    
    categories = {
        "ОСНОВНОЙ МАТЕРИАЛ": [],
        "КЛЕЙ / РАСТВОР": [],
        "АРМИРОВАНИЕ": [],
        "КРЕПЁЖ / АНКЕРА": [],
        "ПРИМЫКАНИЯ": [],
        "ПРОЧИЕ РАСХОДНИКИ": []
    }
    
    for m in mats:
        name, unit, norm, recs, price = m
        name_lower = name.lower()
        price = price or 0
        
        # Классификация
        if any(kw in name_lower for kw in ['кирпич', 'блок газо', 'блок керамз', 'пазогребн', 'пгп', 'камень перегород']):
            cat = "ОСНОВНОЙ МАТЕРИАЛ"
        elif any(kw in name_lower for kw in ['клей', 'раствор', 'смесь сухая', 'смесь кладоч']):
            cat = "КЛЕЙ / РАСТВОР"
        elif any(kw in name_lower for kw in ['сетка', 'армат', 'базальт', 'стеклопласт']):
            cat = "АРМИРОВАНИЕ"
        elif any(kw in name_lower for kw in ['дюбель', 'анкер', 'саморез', 'гвоздь', 'шуруп']):
            cat = "КРЕПЁЖ / АНКЕРА"
        elif any(kw in name_lower for kw in ['уголок', 'закладн', 'скоба', 'пластин', 'связь гибк']):
            cat = "ПРИМЫКАНИЯ"
        elif any(kw in name_lower for kw in ['пена', 'минплит', 'утеплит', 'гидроизол', 'лента']):
            cat = "ПРОЧИЕ РАСХОДНИКИ"
        else:
            cat = "ПРОЧИЕ РАСХОДНИКИ"
        
        categories[cat].append({
            "name": name, "unit": unit, "norm": norm, "recs": recs, "price": price
        })
    
    total_cost = 0
    for cat_name, items in categories.items():
        if not items:
            continue
        print(f"\n  {cat_name}:")
        for item in items:
            cost = item['norm'] * item['price']
            total_cost += cost
            print(f"    {item['recs']:3d}x | {item['norm']:>6.2f} {item['unit']:8s} × {item['price']:>7,.0f} = {cost:>8,.0f} | {item['name'][:38]}")
    
    print(f"\n  {'='*70}")
    print(f"  ИТОГО материалы (без коэф.): {total_cost:,.0f} руб")
    return total_cost

# Анализ каждого типа
analyze_full("КИРПИЧ перегородки 120мм (м²)", "перегородок%120%кирпич")
analyze_full("КИРПИЧ стены 250мм (м³)", "стен%250%кирпич")
analyze_full("ГСБ газосиликат 200мм (м³)", "газосиликат%200")
analyze_full("ЛЕГКОБЕТОН СКЦ 190мм (м³)", "легкобетон")
analyze_full("ПГП пазогребневые 80мм (м²)", "пазогребн")

# Дополнительно — ищем сетку, минплиту, пену
print("\n" + "="*75)
print("  ДОПОЛНИТЕЛЬНЫЕ РАСХОДНИКИ (по всей кладке)")
print("="*75)

extras = con.execute("""
    SELECT material_name, material_unit, median_norm, records
    FROM work_composition
    WHERE (LOWER(work_name) LIKE '%кладк%' OR LOWER(work_name) LIKE '%перегородк%')
    AND (
        LOWER(material_name) LIKE '%сетка%' OR
        LOWER(material_name) LIKE '%минплит%' OR
        LOWER(material_name) LIKE '%пена%' OR
        LOWER(material_name) LIKE '%гидроизол%' OR
        LOWER(material_name) LIKE '%базальт%' OR
        LOWER(material_name) LIKE '%связь гибк%' OR
        LOWER(material_name) LIKE '%лента%'
    )
    ORDER BY records DESC
    LIMIT 20
""").fetchall()

print("\n  Найдено:")
for e in extras:
    print(f"    {e[3]:3d}x | норма {e[2]:>6.2f} {e[1]:8s} | {e[0][:55]}")

con.close()
