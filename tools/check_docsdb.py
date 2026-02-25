import sqlite3, os

db_path = r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp\data\docs.db"
size_mb = os.path.getsize(db_path) / 1024 / 1024
print("docs.db: {:.2f} MB".format(size_mb))

db = sqlite3.connect(db_path)
c = db.cursor()
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in c.fetchall()]
print("Tables:", tables)
for t in tables:
    c.execute("SELECT COUNT(*) FROM " + t)
    cnt = c.fetchone()[0]
    print("  {}: {} rows".format(t, cnt))
db.close()

# Также проверим CHM файлы
chm_dir = r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp\data\chm"
if os.path.exists(chm_dir):
    files = os.listdir(chm_dir)
    print("CHM dir: {} files".format(len(files)))
    for f in files[:5]:
        sz = os.path.getsize(os.path.join(chm_dir, f)) / 1024 / 1024
        print("  {} ({:.1f} MB)".format(f, sz))
else:
    print("CHM dir: empty / not exists")

# Blog data
blog_dir = r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp\data\tbc_blog"
if os.path.exists(blog_dir):
    total = sum(1 for root, dirs, files in os.walk(blog_dir) for f in files)
    print("Blog files: {} total".format(total))
