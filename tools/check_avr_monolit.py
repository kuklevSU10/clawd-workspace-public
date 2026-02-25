import sqlite3, sys
sys.stdout = open(sys.stdout.fileno(), mode='w', encoding='utf-8', buffering=1)

conn = sqlite3.connect(r'C:\Users\kuklev.d.s\clawd\data\avr.db')
c = conn.cursor()

# Схема
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in c.fetchall()]
print("Tables:", tables)

for t in tables[:3]:
    c.execute(f"PRAGMA table_info({t})")
    cols = [r[1] for r in c.fetchall()]
    print(f"\n{t} columns: {cols}")
    c.execute(f"SELECT COUNT(*) FROM {t}")
    print(f"  Rows: {c.fetchone()[0]}")

# Поиск монолитных позиций в AVR
print("\n--- Поиск монолит в AVR ---")
main_table = tables[0]
try:
    c.execute(f"""SELECT * FROM {main_table} 
                  WHERE name LIKE '%монолит%' OR name LIKE '%бетон%' OR name LIKE '%опалубк%' OR name LIKE '%арматур%'
                  LIMIT 5""")
    rows = c.fetchall()
    c.execute(f"PRAGMA table_info({main_table})")
    cols = [r[1] for r in c.fetchall()]
    print(f"Cols: {cols}")
    for r in rows:
        print(dict(zip(cols, r)))
except Exception as e:
    print(f"Error: {e}")

conn.close()
