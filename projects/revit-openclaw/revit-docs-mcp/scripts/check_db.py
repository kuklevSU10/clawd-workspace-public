import sqlite3
DB = r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp\cache\docs.db'
conn = sqlite3.connect(DB)
tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
print("Tables:", tables)
for t in tables:
    n = conn.execute(f"SELECT COUNT(*) FROM {t[0]}").fetchone()[0]
    print(f"  {t[0]}: {n} rows")
conn.close()
