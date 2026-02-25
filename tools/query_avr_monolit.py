"""
Ищем актуальные цены в AVR для 3 пакетов монолита.
Логика: берём median цены по типу работы + материалу.
"""
import sqlite3, sys, json
sys.stdout = open(sys.stdout.fileno(), mode='w', encoding='utf-8', buffering=1)

conn = sqlite3.connect(r'C:\Users\kuklev.d.s\clawd\data\avr.db')
c = conn.cursor()

def median_price(query_str, col='Цена_работ_num'):
    """FTS поиск + median цены."""
    try:
        c.execute(f"""
            SELECT a.{col} FROM avr a
            JOIN avr_fts f ON a.rowid = f.rowid
            WHERE avr_fts MATCH ? AND a.{col} > 0
            ORDER BY a.{col}
        """, (query_str,))
        vals = [r[0] for r in c.fetchall() if r[0] and r[0] > 100]
        if not vals:
            return None, []
        n = len(vals)
        med = vals[n//2]
        return med, vals[:5]   # медиана + первые 5 примеров
    except Exception as e:
        return None, [str(e)]

def search_material(mat_name):
    """Ищем цену материала (Сумма_num / Кол_во_материала_num)."""
    try:
        c.execute("""
            SELECT a.Материал, a.Сумма_num, a.Кол_во_материала_num
            FROM avr a
            JOIN avr_fts f ON a.rowid = f.rowid
            WHERE avr_fts MATCH ?
            AND a.Кол_во_материала_num > 0 AND a.Сумма_num > 0
            ORDER BY a.Сумма_num / a.Кол_во_материала_num
        """, (mat_name,))
        rows = c.fetchall()
        if not rows:
            return None
        prices = [r[1]/r[2] for r in rows if r[2] > 0]
        if not prices:
            return None
        return sorted(prices)[len(prices)//2]  # медиана
    except Exception as e:
        return None

print("=== ОПАЛУБКА — цены работы (руб/м2) ===")
opl_queries = [
    ("монтаж опалубка", "монтаж опалубка"),
    ("опалубка демонтаж", "опалубка демонтаж"),
    ("инвентарная опалубка монтаж", "инвентарная опалубка монтаж"),
]
for label, q in opl_queries:
    med, ex = median_price(q)
    print(f"  [{label}]: медиана={med}, примеры={ex[:3]}")

# Прямой SQL
print("\n  --- прямой SQL ---")
c.execute("""SELECT Вид_работ, Ед_изм_работ, Цена_работ_num, COUNT(*) as cnt
             FROM avr WHERE Вид_работ LIKE '%опалубк%' AND Ед_изм_работ='м2'
             AND Цена_работ_num > 0
             GROUP BY Вид_работ, Ед_изм_работ, Цена_работ_num
             ORDER BY cnt DESC LIMIT 10""")
for r in c.fetchall():
    print(f"  {r}")

print("\n=== АРМИРОВАНИЕ — цены работы (руб/тн) ===")
c.execute("""SELECT Вид_работ, Ед_изм_работ, Цена_работ_num, COUNT(*) as cnt
             FROM avr WHERE (Вид_работ LIKE '%арматур%' OR Вид_работ LIKE '%армир%')
             AND Ед_изм_работ IN ('тн','т') AND Цена_работ_num > 0
             GROUP BY Вид_работ, Ед_изм_работ, Цена_работ_num
             ORDER BY cnt DESC LIMIT 10""")
for r in c.fetchall():
    print(f"  {r}")

print("\n=== БЕТОНИРОВАНИЕ — работа (руб/м3) ===")
c.execute("""SELECT Вид_работ, Ед_изм_работ, Цена_работ_num, COUNT(*) as cnt
             FROM avr WHERE (Вид_работ LIKE '%бетон%' OR Вид_работ LIKE '%монолит%')
             AND Ед_изм_работ='м3' AND Цена_работ_num BETWEEN 500 AND 50000
             GROUP BY Вид_работ, Ед_изм_работ, Цена_работ_num
             ORDER BY cnt DESC LIMIT 15""")
for r in c.fetchall():
    print(f"  {r}")

print("\n=== МАТЕРИАЛЫ — бетон (руб/м3) ===")
c.execute("""SELECT Материал, AVG(Сумма_num/Кол_во_материала_num) as price_per_unit, COUNT(*) as cnt
             FROM avr WHERE Материал LIKE '%Бетон%' AND Материал LIKE '%В%'
             AND Кол_во_материала_num > 0 AND Сумма_num > 0
             AND Единица_измерения_материала='м3'
             GROUP BY Материал ORDER BY cnt DESC LIMIT 15""")
for r in c.fetchall():
    print(f"  {r}")

print("\n=== МАТЕРИАЛЫ — арматура А500 (руб/тн) ===")
c.execute("""SELECT Материал, AVG(Сумма_num/Кол_во_материала_num) as price_per_unit, COUNT(*) as cnt
             FROM avr WHERE (Материал LIKE '%Арматур%' OR Материал LIKE '%А500%')
             AND Единица_измерения_материала IN ('тн','т')
             AND Кол_во_материала_num > 0 AND Сумма_num > 0
             GROUP BY Материал ORDER BY cnt DESC LIMIT 10""")
for r in c.fetchall():
    print(f"  {r}")

conn.close()
