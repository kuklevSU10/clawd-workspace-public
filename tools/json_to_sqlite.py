import json, sqlite3, os, sys

JSON_PATH = r"C:\Users\kuklev.d.s\clawd\tools\calc_db.json"
OUT_PATH = r"C:\Users\kuklev.d.s\AppData\Local\Temp\calc_db.sqlite"

if os.path.exists(OUT_PATH):
    os.remove(OUT_PATH)

with open(JSON_PATH, encoding="utf-8") as f:
    data = json.load(f)

conn = sqlite3.connect(OUT_PATH)
cur = conn.cursor()

# Таблица основных позиций
cur.execute("""
CREATE TABLE positions (
    id INTEGER PRIMARY KEY,
    source TEXT,
    source_row INTEGER,
    name TEXT,
    unit TEXT,
    work_type TEXT,
    work_detail TEXT,
    qty REAL
)
""")

# Таблица подстрок (работы + материалы)
cur.execute("""
CREATE TABLE sub_rows (
    id INTEGER PRIMARY KEY,
    position_id INTEGER,
    mat_type TEXT,   -- '' = работа, 'основ' = основной материал, 'вспом' = вспомогательный
    row_type TEXT,
    name TEXT,
    unit TEXT,
    price REAL,
    coeff REAL,
    FOREIGN KEY (position_id) REFERENCES positions(id)
)
""")

print(f"Импортирую {len(data)} позиций...", flush=True)

for i, rec in enumerate(data):
    cur.execute("""
        INSERT INTO positions (source, source_row, name, unit, work_type, work_detail, qty)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        rec.get("source", ""),
        rec.get("source_row", 0),
        rec.get("name", ""),
        rec.get("unit", ""),
        rec.get("work_type", ""),
        rec.get("work_detail", ""),
        rec.get("qty", 0),
    ))
    pos_id = cur.lastrowid

    for sub in rec.get("sub_rows", []):
        cur.execute("""
            INSERT INTO sub_rows (position_id, mat_type, row_type, name, unit, price, coeff)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            pos_id,
            sub.get("mat_type", ""),
            sub.get("row_type", ""),
            sub.get("name", ""),
            sub.get("unit", ""),
            sub.get("price", 0),
            sub.get("coeff", 0),
        ))

# Индексы для быстрого поиска
cur.execute("CREATE INDEX idx_positions_name ON positions(name)")
cur.execute("CREATE INDEX idx_sub_mat_type ON sub_rows(mat_type)")
cur.execute("CREATE INDEX idx_sub_pos ON sub_rows(position_id)")

conn.commit()
conn.close()

size_mb = os.path.getsize(OUT_PATH) / 1024 / 1024
pos_count = len(data)
sub_count = sum(len(r.get("sub_rows", [])) for r in data)

print(f"[OK] {OUT_PATH}", flush=True)
print(f"     positions: {pos_count:,} | sub_rows: {sub_count:,} | size: {size_mb:.1f} MB", flush=True)
