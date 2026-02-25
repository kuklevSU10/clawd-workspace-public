import sqlite3, sys
sys.stdout = open(sys.stdout.fileno(), mode='w', encoding='utf-8', buffering=1)

conn = sqlite3.connect(r'C:\Users\kuklev.d.s\clawd\data\avr.db')
c = conn.cursor()

# Поиск монолитных работ
print("=== ОПАЛУБКА ===")
c.execute("""SELECT Вид_работ, Ед_изм_работ, Цена_работ_num, Материал, Единица_измерения_материала, Норма_расхода_num
             FROM avr WHERE Вид_работ LIKE '%опалубк%' LIMIT 5""")
for r in c.fetchall():
    print(r)

print("\n=== АРМИРОВАНИЕ ===")
c.execute("""SELECT Вид_работ, Ед_изм_работ, Цена_работ_num, Материал, Единица_измерения_материала, Норма_расхода_num
             FROM avr WHERE Вид_работ LIKE '%армир%' AND Вид_работ LIKE '%монолит%' LIMIT 5""")
for r in c.fetchall():
    print(r)

print("\n=== БЕТОНИРОВАНИЕ ===")
c.execute("""SELECT Вид_работ, Ед_изм_работ, Цена_работ_num, Материал, Единица_измерения_материала, Норма_расхода_num
             FROM avr WHERE (Вид_работ LIKE '%бетон%' OR Вид_работ LIKE '%укладк%') 
             AND Вид_работ LIKE '%монолит%' LIMIT 5""")
for r in c.fetchall():
    print(r)

print("\n=== ВИДЫ РАБОТ уникальные (монолит) ===")
c.execute("""SELECT DISTINCT Вид_работ, Ед_изм_работ, COUNT(*) as cnt
             FROM avr WHERE Вид_работ_1 LIKE '%монолит%' OR Вид_работ LIKE '%монолит%' OR Вид_работ LIKE '%ж/б%'
             GROUP BY Вид_работ, Ед_изм_работ ORDER BY cnt DESC LIMIT 20""")
for r in c.fetchall():
    print(r)

print("\n=== Разделы сметы (монолит) ===")
c.execute("""SELECT DISTINCT Раздел_сметы_1, Раздел_сметы_2, COUNT(*) as cnt
             FROM avr WHERE Раздел_сметы LIKE '%монолит%' OR Раздел_сметы_1 LIKE '%монолит%' OR Раздел_сметы_2 LIKE '%ж/б%'
             GROUP BY Раздел_сметы_1, Раздел_сметы_2 ORDER BY cnt DESC LIMIT 10""")
for r in c.fetchall():
    print(r)

conn.close()
