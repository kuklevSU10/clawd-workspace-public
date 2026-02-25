"""Import CSV files to SQLite, filtering for 2025+ rows only."""
import csv
import sqlite3
import os
import time

csv.field_size_limit(10 * 1024 * 1024)

DATA_DIR = r"C:\Users\kuklev.d.s\clawd\data"
os.makedirs(DATA_DIR, exist_ok=True)

CONFIGS = [
    {
        "name": "AVR",
        "csv_path": r"C:\Users\kuklev.d.s\Downloads\Лосев\АВР.csv",
        "db_path": os.path.join(DATA_DIR, "avr.db"),
        "table": "avr",
        "date_col_index": 4,
    },
    {
        "name": "Materials",
        "csv_path": r"C:\Users\kuklev.d.s\Downloads\Лосев\Материалы (поступление).csv",
        "db_path": os.path.join(DATA_DIR, "materials.db"),
        "table": "materials",
        "date_col_index": 0,
    },
    {
        "name": "M29",
        "csv_path": r"C:\Users\kuklev.d.s\Downloads\Лосев\М29.csv",
        "db_path": os.path.join(DATA_DIR, "m29.db"),
        "table": "m29",
        "date_col_index": 0,
    },
]

def sanitize_col(name):
    return name.strip().replace(".", "_").replace(" ", "_").replace("(", "").replace(")", "")

def import_csv(cfg):
    print(f"\n=== {cfg['name']} ===", flush=True)
    print(f"Source: {cfg['csv_path']}", flush=True)
    start = time.time()
    
    if os.path.exists(cfg["db_path"]):
        os.remove(cfg["db_path"])
    
    conn = sqlite3.connect(cfg["db_path"])
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=OFF")
    cur = conn.cursor()
    
    with open(cfg["csv_path"], "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f, delimiter=";")
        header = next(reader)
        cols = [sanitize_col(h) for h in header]
        
        print(f"Columns ({len(cols)}): {cols[:5]}...", flush=True)
        
        col_defs = ", ".join(f'"{c}" TEXT' for c in cols)
        cur.execute(f'CREATE TABLE {cfg["table"]} (id INTEGER PRIMARY KEY AUTOINCREMENT, {col_defs})')
        
        placeholders = ", ".join("?" * len(cols))
        quoted_cols = ", ".join('"' + c + '"' for c in cols)
        insert_sql = 'INSERT INTO {} ({}) VALUES ({})'.format(cfg["table"], quoted_cols, placeholders)
        
        batch = []
        total = 0
        imported = 0
        di = cfg["date_col_index"]
        
        for row in reader:
            total += 1
            if total % 100000 == 0:
                elapsed = time.time() - start
                print(f"  Read {total:,} rows, imported {imported:,} ({elapsed:.0f}s)", flush=True)
            
            if len(row) <= di:
                continue
            date_val = row[di].strip()
            if date_val.startswith("2025") or date_val.startswith("2026"):
                if len(row) < len(cols):
                    row.extend([""] * (len(cols) - len(row)))
                elif len(row) > len(cols):
                    row = row[:len(cols)]
                batch.append(row)
                imported += 1
                
                if len(batch) >= 5000:
                    cur.executemany(insert_sql, batch)
                    conn.commit()
                    batch = []
        
        if batch:
            cur.executemany(insert_sql, batch)
            conn.commit()
    
    elapsed = time.time() - start
    size_mb = os.path.getsize(cfg["db_path"]) / (1024 * 1024)
    print(f"DONE: {imported:,} rows imported from {total:,} total ({elapsed:.1f}s, {size_mb:.1f}MB)", flush=True)
    conn.close()
    return imported

if __name__ == "__main__":
    grand_total = 0
    for cfg in CONFIGS:
        grand_total += import_csv(cfg)
    print(f"\n=== ALL DONE: {grand_total:,} rows total ===", flush=True)
