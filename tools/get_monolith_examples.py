import duckdb, json

DB = r"C:\Users\kuklev.d.s\clawd\tools\prices.duckdb"
con = duckdb.connect(DB)

print("=== Монолитные РАБОТЫ (АВР 2025) ===")
works = con.execute("""
    SELECT work_name, unit, median_price, min(avg_price*0.7) as approx_min, max_price, records
    FROM work_prices
    WHERE (
        LOWER(work_name) LIKE '%монолит%' OR
        LOWER(work_name) LIKE '%бетониров%' OR
        LOWER(work_name) LIKE '%опалубк%' OR
        LOWER(work_name) LIKE '%армировани%' OR
        LOWER(work_name) LIKE '%перекрыти%' OR
        LOWER(work_name) LIKE '%фундамент%' OR
        LOWER(work_name) LIKE '%колонн%' OR
        LOWER(work_name) LIKE '%ригел%' OR
        LOWER(work_name) LIKE '%пилон%'
    )
    GROUP BY work_name, unit, median_price, max_price, records
    ORDER BY records DESC
    LIMIT 25
""").fetchall()

for w in works:
    print(f"  {w[5]:4d}x | {w[2]:>10,.0f} {w[1]:6s} | {w[0][:65]}")

print("\n=== Монолитные МАТЕРИАЛЫ (АВР 2025) ===")
mats = con.execute("""
    SELECT material_name, unit, median_price, max_price, records
    FROM material_prices
    WHERE (
        LOWER(material_name) LIKE '%бетон%' OR
        LOWER(material_name) LIKE '%арматур%' OR
        LOWER(material_name) LIKE '%опалубк%'
    )
    ORDER BY records DESC
    LIMIT 20
""").fetchall()

for m in mats:
    print(f"  {m[4]:4d}x | {m[2]:>10,.0f} {m[1]:6s} | {m[0][:65]}")

print("\n=== НОРМЫ РАСХОДА монолит (work_composition) ===")
comp = con.execute("""
    SELECT wc.work_name, wc.work_unit, wc.material_name, wc.material_unit, wc.median_norm, wc.records
    FROM work_composition wc
    WHERE (
        LOWER(wc.work_name) LIKE '%монолит%' OR
        LOWER(wc.work_name) LIKE '%бетониров%'
    )
    ORDER BY wc.records DESC
    LIMIT 30
""").fetchall()

for c in comp:
    print(f"  {c[5]:3d}x | {c[0][:35]:35s} | norm={c[4]:.3f} {c[3]:8s} | {c[2][:40]}")

con.close()
