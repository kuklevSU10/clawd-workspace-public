import duckdb
con = duckdb.connect(r'C:\Users\kuklev.d.s\clawd\tools\prices.duckdb')
tables = con.execute('SHOW TABLES').fetchall()
print("Tables:", tables)
for t in tables:
    cnt = con.execute(f'SELECT COUNT(*) FROM {t[0]}').fetchone()[0]
    cols = con.execute(f'PRAGMA table_info({t[0]})').fetchall()
    print(f"\n{t[0]}: {cnt} rows")
    print("Columns:", [c[1] for c in cols])
