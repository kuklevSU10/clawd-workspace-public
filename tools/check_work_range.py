import duckdb

DB = r"C:\Users\kuklev.d.s\clawd\tools\prices.duckdb"
con = duckdb.connect(DB)

print("="*70)
print("  ДИАПАЗОН ЦЕН НА КЛАДОЧНЫЕ РАБОТЫ (2025)")
print("="*70)

queries = [
    ("Кирпич 120мм перегородки", "LOWER(work_name) LIKE '%кладка%перегород%120%кирпич%' OR LOWER(work_name) LIKE '%кирпичная перегородка%120%'"),
    ("ГСБ 200мм стены", "LOWER(work_name) LIKE '%газосиликат%200%'"),
    ("ГСБ 100мм перегородки", "LOWER(work_name) LIKE '%газосиликат%100%' OR LOWER(work_name) LIKE '%гсб%100%'"),
    ("СКЦ/Легкобетон 190мм", "LOWER(work_name) LIKE '%легкобетон%190%' OR LOWER(work_name) LIKE '%керамзитобетон%190%'"),
    ("ПГП перегородки", "LOWER(work_name) LIKE '%пазогребн%'"),
]

for title, where in queries:
    print(f"\n{title}:")
    rows = con.execute(f"""
        SELECT work_name, unit, median_price, max_price, records, last_date
        FROM work_prices
        WHERE {where}
        ORDER BY records DESC
        LIMIT 5
    """).fetchall()
    
    if not rows:
        print("  (нет данных)")
        continue
    
    prices = [r[2] for r in rows]
    max_prices = [r[3] for r in rows if r[3]]
    
    print(f"  Медиана: {min(prices):,.0f} — {max(prices):,.0f}")
    if max_prices:
        print(f"  Макс цена (из АВР): до {max(max_prices):,.0f}")
    
    for r in rows[:3]:
        print(f"    {r[4]:4d}x | {r[2]:>7,.0f} (max {r[3] or 0:>7,.0f}) | {r[0][:40]}")

con.close()

print("\n" + "="*70)
print("  ВЫВОД: Это цены ТОЛЬКО ЗА РАБОТУ (руки), без материалов!")
print("  Если нужны комплексные — они выше.")
print("="*70)
