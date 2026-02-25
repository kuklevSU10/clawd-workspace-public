"""
Аналитика кладочных работ из АВР
Цель: найти диапазоны цен для каждого типа кладки
"""
import duckdb

DB = r"C:\Users\kuklev.d.s\clawd\tools\prices.duckdb"
con = duckdb.connect(DB)

# Сначала проверим схему
print("Схема work_prices:")
cols = con.execute("DESCRIBE work_prices").fetchall()
for c in cols:
    print(f"  {c[0]}: {c[1]}")

def analyze_works(title, where_clause):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")
    
    works = con.execute(f"""
        SELECT work_name, unit, median_price, records, last_date
        FROM work_prices
        WHERE {where_clause}
        ORDER BY records DESC
        LIMIT 10
    """).fetchall()
    
    if not works:
        print("  НЕТ ДАННЫХ")
        return []
    
    print(f"  Найдено работ: {len(works)}")
    print(f"  {'─'*68}")
    
    prices = []
    for w in works:
        name, unit, median, recs, dt = w
        prices.append(median)
        print(f"  {recs:4d}x | {median:>8,.0f} {unit:6s} | {name[:45]}")
    
    if prices:
        avg = sum(prices) / len(prices)
        print(f"  {'─'*68}")
        print(f"  ДИАПАЗОН: {min(prices):,.0f} — {max(prices):,.0f} | среднее: {avg:,.0f}")
    
    return prices


def analyze_materials(title, where_clause):
    print(f"\n  Материалы:")
    mats = con.execute(f"""
        SELECT material_name, unit, median_price, records
        FROM material_prices
        WHERE {where_clause}
        ORDER BY records DESC
        LIMIT 5
    """).fetchall()
    
    for m in mats:
        name, unit, median, recs = m
        print(f"    {recs:3d}x | {median:>8,.0f} {unit:6s} | {name[:50]}")


print("\n" + "="*70)
print("  АНАЛИТИКА КЛАДОЧНЫХ РАБОТ — АВР 2025")
print("="*70)

# 1. ГСБ 100мм
p1 = analyze_works(
    "ГСБ 100мм (газосиликат перегородки)",
    """(LOWER(work_name) LIKE '%газосиликат%' OR LOWER(work_name) LIKE '%гсб%')
       AND LOWER(work_name) LIKE '%100%'"""
)
analyze_materials("", "LOWER(material_name) LIKE '%газосиликат%100%'")

# 2. ГСБ 200мм
p2 = analyze_works(
    "ГСБ 200мм (газосиликат стены)",
    """(LOWER(work_name) LIKE '%газосиликат%' OR LOWER(work_name) LIKE '%гсб%')
       AND LOWER(work_name) LIKE '%200%'"""
)
analyze_materials("", "LOWER(material_name) LIKE '%газосиликат%200%'")

# 3. ПГП 80мм
p3 = analyze_works(
    "ПГП 80мм (пазогребневые плиты)",
    """LOWER(work_name) LIKE '%пазогребн%' OR LOWER(work_name) LIKE '%пгп%'"""
)
analyze_materials("", "LOWER(material_name) LIKE '%пазогребн%' OR LOWER(material_name) LIKE '%пгп%'")

# 4. СКЦ 190мм
p4 = analyze_works(
    "СКЦ 190мм (керамзитобетонные/легкобетонные блоки)",
    """(LOWER(work_name) LIKE '%керамзитобетон%' OR LOWER(work_name) LIKE '%скц%' OR LOWER(work_name) LIKE '%легкобетон%')
       AND LOWER(work_name) LIKE '%190%'"""
)
analyze_materials("", "LOWER(material_name) LIKE '%керамзитобетон%' OR LOWER(material_name) LIKE '%скц%'")

# 5. Кирпич 120мм
p5 = analyze_works(
    "Кирпич 120мм (перегородки)",
    """LOWER(work_name) LIKE '%кирпич%' AND LOWER(work_name) LIKE '%120%'"""
)
analyze_materials("", "LOWER(material_name) LIKE '%кирпич%рядов%'")

con.close()

print("\n" + "="*70)
print("  СВОДКА ДИАПАЗОНОВ")
print("="*70)
if p1: print(f"  ГСБ 100мм:    {min(p1):>6,.0f} — {max(p1):>6,.0f} руб/м²")
if p2: print(f"  ГСБ 200мм:    {min(p2):>6,.0f} — {max(p2):>6,.0f} руб/м³")
if p3: print(f"  ПГП 80мм:     {min(p3):>6,.0f} — {max(p3):>6,.0f} руб/м²")
if p4: print(f"  СКЦ 190мм:    {min(p4):>6,.0f} — {max(p4):>6,.0f} руб/м³")
if p5: print(f"  Кирпич 120мм: {min(p5):>6,.0f} — {max(p5):>6,.0f} руб/м²")
