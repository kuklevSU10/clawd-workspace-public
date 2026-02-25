import duckdb

DB = r"C:\Users\kuklev.d.s\clawd\tools\prices.duckdb"
con = duckdb.connect(DB)

print("="*70)
print("  АКТУАЛЬНОСТЬ ЦЕН НА РАБОТЫ")
print("="*70)

# Кладочные работы с датами
works = con.execute("""
    SELECT work_name, unit, median_price, records, last_date
    FROM work_prices
    WHERE (
        LOWER(work_name) LIKE '%кладк%' OR
        LOWER(work_name) LIKE '%перегородок%кирпич%' OR
        LOWER(work_name) LIKE '%газосиликат%' OR
        LOWER(work_name) LIKE '%пазогребн%' OR
        LOWER(work_name) LIKE '%легкобетон%'
    )
    ORDER BY records DESC
    LIMIT 20
""").fetchall()

print("\nТОП-20 кладочных работ (по кол-ву записей):")
print(f"{'Записей':>6} | {'Цена':>8} | {'Ед.':6} | {'Дата':10} | Наименование")
print("-"*70)

for w in works:
    name, unit, price, recs, date = w
    print(f"{recs:6d} | {price:>8,.0f} | {unit:6s} | {str(date)[:10]:10} | {name[:35]}")

# Общая статистика по датам
print("\n" + "="*70)
print("  СТАТИСТИКА ПО ДАТАМ (work_prices)")
print("="*70)

stats = con.execute("""
    SELECT 
        MIN(last_date) as oldest,
        MAX(last_date) as newest,
        COUNT(*) as total
    FROM work_prices
""").fetchone()

print(f"  Всего записей: {stats[2]}")
print(f"  Самая старая: {stats[0]}")
print(f"  Самая новая: {stats[1]}")

# Распределение по годам
print("\n  Распределение по годам:")
years = con.execute("""
    SELECT 
        SUBSTR(last_date, 1, 4) as year,
        COUNT(*) as cnt
    FROM work_prices
    WHERE last_date IS NOT NULL
    GROUP BY year
    ORDER BY year DESC
    LIMIT 5
""").fetchall()

for y in years:
    print(f"    {y[0]}: {y[1]} записей")

con.close()
