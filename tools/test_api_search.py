import sqlite3

DB = r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp\cache\docs.db"
db = sqlite3.connect(DB)

print("=== Тест 1: FilteredElementCollector ===")
rows = db.execute("""
    SELECT short_name, member_type, namespace, summary
    FROM revit_api_members
    WHERE short_name LIKE '%FilteredElement%'
    LIMIT 5
""").fetchall()
for r in rows:
    print(f"  [{r[1]}] {r[0]} | {r[2]}")
    print(f"    {r[3][:100]}")

print("\n=== Тест 2: FTS поиск 'wall volume thickness' ===")
rows = db.execute("""
    SELECT m.short_name, m.member_type, m.summary
    FROM revit_api_fts f
    JOIN revit_api_members m ON m.id = f.rowid
    WHERE revit_api_fts MATCH 'wall volume'
    LIMIT 5
""").fetchall()
for r in rows:
    print(f"  [{r[1]}] {r[0]}")
    print(f"    {r[2][:120]}")

print("\n=== Тест 3: BuiltInParameter поиск ===")
rows = db.execute("""
    SELECT short_name, summary FROM revit_api_members
    WHERE full_name LIKE '%BuiltInParameter%' AND member_type = 'Field'
    AND short_name LIKE '%WALL%THICK%'
    LIMIT 5
""").fetchall()
for r in rows:
    print(f"  {r[0]}: {r[1][:100]}")

print("\n=== Статистика ===")
for r in db.execute("SELECT member_type, COUNT(*) FROM revit_api_members GROUP BY member_type ORDER BY 2 DESC"):
    print(f"  {r[0]}: {r[1]}")

db.close()
