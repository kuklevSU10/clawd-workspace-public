import duckdb, os

print("=== DuckDB ===")
DB = r"C:\Users\kuklev.d.s\clawd\tools\prices.duckdb"
if os.path.exists(DB):
    con = duckdb.connect(DB)
    tables = [r[0] for r in con.execute("SHOW TABLES").fetchall()]
    print(f"Tables: {tables}")
    for t in tables:
        cnt = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  {t}: {cnt} rows")
    con.close()
else:
    print("DB NOT FOUND!")

print("\n=== Embeddings ===")
for f in ["avr_embs.npz", "avr_names.json", "vor_embs.npz", "vor_positions.json"]:
    path = rf"C:\Users\kuklev.d.s\clawd\tools\{f}"
    if os.path.exists(path):
        sz = os.path.getsize(path)
        print(f"  {f}: {sz:,} bytes ✓")
    else:
        print(f"  {f}: MISSING ❌")

print("\n=== Agents ===")
agents_dir = r"C:\Users\kuklev.d.s\clawd\agents"
if os.path.exists(agents_dir):
    for f in os.listdir(agents_dir):
        print(f"  {f}")
else:
    print("agents/ folder missing")

print("\n=== All OK ===")
