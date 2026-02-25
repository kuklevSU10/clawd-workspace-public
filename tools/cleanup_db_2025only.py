"""
Пересобираем work_prices и work_composition только 2025+
material_prices уже корректна (2025-01 — 2025-11)
"""
import duckdb

DB = r"C:\Users\kuklev.d.s\clawd\tools\prices.duckdb"
AVR = "C:/Users/kuklev.d.s/Downloads/Лосев/АВР.csv"

con = duckdb.connect(DB)

print("=== До пересборки ===")
for tbl in ["work_prices", "material_prices", "work_composition"]:
    n = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
    print(f"  {tbl}: {n} строк")

# Пересоздаём work_prices — только 2025
print("\nПересоздаём work_prices (только 2025+)...")
con.execute("DROP TABLE IF EXISTS work_prices")
con.execute(f"""
    CREATE TABLE work_prices AS
    SELECT
        "Вид работ" AS work_name,
        "Вид работ.1" AS work_category,
        "Ед.изм.работ" AS unit,
        ROUND(AVG(TRY_CAST(REPLACE(CAST("Цена работ с коэффициентом" AS VARCHAR),',','.') AS DOUBLE)),2) AS avg_price,
        ROUND(MEDIAN(TRY_CAST(REPLACE(CAST("Цена работ с коэффициентом" AS VARCHAR),',','.') AS DOUBLE)),2) AS median_price,
        ROUND(MAX(TRY_CAST(REPLACE(CAST("Цена работ с коэффициентом" AS VARCHAR),',','.') AS DOUBLE)),2) AS max_price,
        COUNT(*) AS records,
        MAX(TRY_CAST("Дата" AS DATE)) AS last_date
    FROM read_csv_auto('{AVR}', delim=';', header=true, ignore_errors=true)
    WHERE YEAR(TRY_CAST("Дата" AS DATE)) >= 2025
      AND "Вид работ" IS NOT NULL
      AND TRY_CAST(REPLACE(CAST("Цена работ с коэффициентом" AS VARCHAR),',','.') AS DOUBLE) > 0
    GROUP BY 1,2,3
    HAVING COUNT(*) >= 2
    ORDER BY records DESC
""")
n = con.execute("SELECT COUNT(*) FROM work_prices").fetchone()[0]
print(f"  work_prices: {n} строк ✓")

# Пересоздаём work_composition — только 2025
print("Пересоздаём work_composition (только 2025+)...")
con.execute("DROP TABLE IF EXISTS work_composition")
con.execute(f"""
    CREATE TABLE work_composition AS
    SELECT
        "Вид работ" AS work_name,
        "Вид работ.1" AS work_category,
        "Ед.изм.работ" AS work_unit,
        "Материал" AS material_name,
        "Единица измерения материала" AS material_unit,
        ROUND(MEDIAN(TRY_CAST(REPLACE(CAST("Норма расхода мат-ла" AS VARCHAR),',','.') AS DOUBLE)),4) AS median_norm,
        COUNT(*) AS records
    FROM read_csv_auto('{AVR}', delim=';', header=true, ignore_errors=true)
    WHERE YEAR(TRY_CAST("Дата" AS DATE)) >= 2025
      AND "Материал" IS NOT NULL AND "Материал" != ''
      AND "Вид работ" IS NOT NULL
    GROUP BY 1,2,3,4,5
    ORDER BY work_name, records DESC
""")
n = con.execute("SELECT COUNT(*) FROM work_composition").fetchone()[0]
print(f"  work_composition: {n} строк ✓")

con.execute("DROP TABLE IF EXISTS work_names")
con.execute("CREATE TABLE work_names AS SELECT DISTINCT work_name, work_unit FROM work_composition")
n = con.execute("SELECT COUNT(*) FROM work_names").fetchone()[0]
print(f"  work_names: {n} уникальных ✓")

# Сэмпл для проверки
print("\n=== Топ-5 монолитных работ (2025) ===")
rows = con.execute("""
    SELECT work_name, unit, median_price, records
    FROM work_prices
    WHERE LOWER(work_name) LIKE '%монолит%' OR LOWER(work_name) LIKE '%бетониров%'
    ORDER BY records DESC LIMIT 5
""").fetchall()
for r in rows:
    print(f"  {r[3]:4d}x | {r[2]:>10,.0f} {r[1]:6s} | {r[0][:60]}")

con.close()
print("\nГотово! Только 2025+")
