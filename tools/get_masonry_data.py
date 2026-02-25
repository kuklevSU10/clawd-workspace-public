import duckdb

DB = r"C:\Users\kuklev.d.s\clawd\tools\prices.duckdb"
con = duckdb.connect(DB)

print("=== КЛАДОЧНЫЕ РАБОТЫ (work_prices) ===")
works = con.execute("""
    SELECT work_name, unit, median_price, records
    FROM work_prices
    WHERE (
        LOWER(work_name) LIKE '%кладк%' OR
        LOWER(work_name) LIKE '%кирпич%' OR
        LOWER(work_name) LIKE '%блок%' OR
        LOWER(work_name) LIKE '%перегородк%' OR
        LOWER(work_name) LIKE '%перемычк%' OR
        LOWER(work_name) LIKE '%газобетон%' OR
        LOWER(work_name) LIKE '%керамзит%' OR
        LOWER(work_name) LIKE '%пеноблок%'
    )
    ORDER BY records DESC
    LIMIT 30
""").fetchall()

for w in works:
    print(f"  {w[3]:4d}x | {w[2]:>10,.0f} {w[1]:6s} | {w[0][:65]}")

print("\n=== КЛАДОЧНЫЕ МАТЕРИАЛЫ (material_prices) ===")
mats = con.execute("""
    SELECT material_name, unit, median_price, records
    FROM material_prices
    WHERE (
        LOWER(material_name) LIKE '%кирпич%' OR
        LOWER(material_name) LIKE '%блок%' OR
        LOWER(material_name) LIKE '%раствор%' OR
        LOWER(material_name) LIKE '%сетка клад%' OR
        LOWER(material_name) LIKE '%газобетон%' OR
        LOWER(material_name) LIKE '%керамзит%'
    )
    ORDER BY records DESC
    LIMIT 25
""").fetchall()

for m in mats:
    print(f"  {m[3]:4d}x | {m[2]:>10,.0f} {m[1]:6s} | {m[0][:65]}")

print("\n=== НОРМЫ РАСХОДА для кладки (work_composition) ===")
comp = con.execute("""
    SELECT work_name, material_name, material_unit, median_norm, records
    FROM work_composition
    WHERE (
        LOWER(work_name) LIKE '%кладк%' OR
        LOWER(work_name) LIKE '%кирпич%' OR
        LOWER(work_name) LIKE '%перегородк%'
    )
    AND median_norm > 0
    ORDER BY records DESC
    LIMIT 30
""").fetchall()

for c in comp:
    print(f"  {c[4]:3d}x | {c[0][:35]:35s} | norm={c[3]:.3f} {c[2]:8s} | {c[1][:40]}")

con.close()
