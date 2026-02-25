import sqlite3, os, json

db_path = r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp\cache\docs.db"
print("cache/docs.db: {:.1f} MB".format(os.path.getsize(db_path)/1024/1024))

db = sqlite3.connect(db_path)
tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
for t in tables:
    cnt = db.execute("SELECT COUNT(*) FROM " + t).fetchone()[0]
    print("  {}: {} rows".format(t, cnt))

# Образец поста
cols = [r[1] for r in db.execute("PRAGMA table_info(tbc_posts)").fetchall()]
print("\ntbc_posts columns:", cols)
row = db.execute("SELECT * FROM tbc_posts LIMIT 1").fetchone()
print("Sample:", str(row)[:200])

# Проверка embeddings - есть ли данные
emb_row = db.execute("SELECT * FROM tbc_embeddings LIMIT 1").fetchone()
has_emb = emb_row is not None and emb_row[1] is not None
print("\nEmbeddings populated:", has_emb)
if has_emb:
    import struct
    blob = emb_row[1]
    dim = len(blob) // 4
    print("Embedding dimensions:", dim)

db.close()

# API index
idx_path = r"C:\Users\kuklev.d.s\.agents\skills\revit-api\data\api_index.json"
if os.path.exists(idx_path):
    idx = json.load(open(idx_path))
    types = idx if isinstance(idx, list) else idx.get("types", list(idx.values())[0] if idx else [])
    print("\nAPI index: {:.1f} MB, {} entries".format(os.path.getsize(idx_path)/1024/1024, len(types)))
