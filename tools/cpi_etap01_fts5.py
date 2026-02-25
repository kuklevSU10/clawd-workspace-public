"""
CPI Etap 0.1: Create FTS5 virtual tables for full-text search
"""
import sqlite3
import sys
import time

sys.stdout.reconfigure(encoding='utf-8')

DATA_DIR = r'C:\Users\kuklev.d.s\clawd\data'

def create_fts5(db_path, table_name, fts_name, columns):
    """Create FTS5 virtual table and rebuild index."""
    print(f"\n{'='*60}", flush=True)
    print(f"[FTS5] {db_path} -> {fts_name}", flush=True)
    print(f"  Columns: {columns}", flush=True)
    
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    
    # Drop existing FTS table if exists
    try:
        cur.execute(f"DROP TABLE IF EXISTS {fts_name}")
        conn.commit()
        print(f"  Dropped existing {fts_name} (if any)", flush=True)
    except Exception as e:
        print(f"  [WARN] Drop failed: {e}", flush=True)
    
    # Build column list with quotes for Cyrillic names
    col_list = ', '.join(f'"{c}"' for c in columns)
    
    # Create FTS5 virtual table
    create_sql = (
        f'CREATE VIRTUAL TABLE IF NOT EXISTS {fts_name} USING fts5('
        f'{col_list}, content={table_name}, content_rowid=id)'
    )
    print(f"  SQL: {create_sql[:120]}...", flush=True)
    
    t0 = time.time()
    cur.execute(create_sql)
    conn.commit()
    print(f"  Created in {time.time()-t0:.2f}s", flush=True)
    
    # Rebuild index
    print(f"  Rebuilding index...", flush=True)
    t0 = time.time()
    cur.execute(f"INSERT INTO {fts_name}({fts_name}) VALUES('rebuild')")
    conn.commit()
    elapsed = time.time() - t0
    print(f"  Rebuilt in {elapsed:.2f}s", flush=True)
    
    # Verify: count indexed rows
    cur.execute(f"SELECT COUNT(*) FROM {fts_name}")
    fts_count = cur.fetchone()[0]
    
    cur.execute(f"SELECT COUNT(*) FROM {table_name}")
    table_count = cur.fetchone()[0]
    
    print(f"  Indexed: {fts_count} / {table_count} rows", flush=True)
    
    # Test search
    test_term = columns[0]  # Just test that it works
    try:
        cur.execute(f"SELECT COUNT(*) FROM {fts_name} WHERE {fts_name} MATCH '*'")
    except:
        pass  # '*' may not work, that's fine
    
    conn.close()
    
    return {
        'db': db_path,
        'fts_name': fts_name,
        'columns': columns,
        'indexed': fts_count,
        'total': table_count,
        'rebuild_time': elapsed
    }


results = []

# 1. avr.db
r = create_fts5(
    f'{DATA_DIR}\\avr.db',
    'avr',
    'avr_fts',
    ['Вид_работ', 'Вид_работ_1', 'Вид_работ_2', 'Вид_работ_3',
     'Материал', 'Раздел_сметы', 'Раздел_сметы_1', 'Раздел_сметы_2']
)
results.append(r)

# 2. materials.db
r = create_fts5(
    f'{DATA_DIR}\\materials.db',
    'materials',
    'materials_fts',
    ['Номенклатура', 'Наименование_поставщика', 'Группа_материалов']
)
results.append(r)

# 3. m29.db
r = create_fts5(
    f'{DATA_DIR}\\m29.db',
    'm29',
    'm29_fts',
    ['Вид_работ', 'Вид_работ_1', 'Вид_работ_2', 'Вид_работ_3',
     'Наименование_материала']
)
results.append(r)

# Summary
print(f"\n{'='*60}", flush=True)
print("[SUMMARY] FTS5 Creation Results:", flush=True)
for r in results:
    print(f"  {r['fts_name']}: {r['indexed']}/{r['total']} rows, "
          f"rebuild {r['rebuild_time']:.2f}s, "
          f"cols: {len(r['columns'])}", flush=True)

# Quick search tests
print(f"\n[TEST] Quick FTS5 search tests:", flush=True)

# Test avr_fts
conn = sqlite3.connect(f'{DATA_DIR}\\avr.db')
cur = conn.cursor()
t0 = time.time()
cur.execute("""
    SELECT COUNT(*) FROM avr_fts WHERE avr_fts MATCH '"кладка"'
""")
cnt = cur.fetchone()[0]
print(f"  avr_fts MATCH 'кладка': {cnt} rows ({time.time()-t0:.4f}s)", flush=True)
conn.close()

# Test materials_fts
conn = sqlite3.connect(f'{DATA_DIR}\\materials.db')
cur = conn.cursor()
t0 = time.time()
cur.execute("""
    SELECT COUNT(*) FROM materials_fts WHERE materials_fts MATCH '"кирпич"'
""")
cnt = cur.fetchone()[0]
print(f"  materials_fts MATCH 'кирпич': {cnt} rows ({time.time()-t0:.4f}s)", flush=True)
conn.close()

# Test m29_fts
conn = sqlite3.connect(f'{DATA_DIR}\\m29.db')
cur = conn.cursor()
t0 = time.time()
cur.execute("""
    SELECT COUNT(*) FROM m29_fts WHERE m29_fts MATCH '"кладка"'
""")
cnt = cur.fetchone()[0]
print(f"  m29_fts MATCH 'кладка': {cnt} rows ({time.time()-t0:.4f}s)", flush=True)
conn.close()

print("\n[DONE] Etap 0.1 complete!", flush=True)
