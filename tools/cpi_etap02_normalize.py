"""
CPI Etap 0.2: Normalize numeric text fields -> REAL columns with _num suffix
Handles Russian number format: "1 500,75" -> 1500.75
"""
import sqlite3
import sys
import time

sys.stdout.reconfigure(encoding='utf-8')

DATA_DIR = r'C:\Users\kuklev.d.s\clawd\data'

# Configuration: {db_file: {table: [(source_col, target_col), ...]}}
NORMALIZATIONS = {
    'avr.db': {
        'table': 'avr',
        'columns': [
            ('Цена_работ', 'Цена_работ_num'),
            ('Цена_работ_с_коэффициентом', 'Цена_работ_с_коэффициентом_num'),
            ('Сумма', 'Сумма_num'),
            ('Норма_расхода_мат-ла', 'Норма_расхода_num'),
            ('Кол-во_материала', 'Кол_во_материала_num'),
            ('Коэффициент_на_работу', 'Коэффициент_num'),
        ]
    },
    'materials.db': {
        'table': 'materials',
        'columns': [
            ('Цена', 'Цена_num'),
            ('Сумма', 'Сумма_num'),
            ('Кол-во', 'Кол_во_num'),
            ('Сумма_документа', 'Сумма_документа_num'),
            ('Цена_доставки', 'Цена_доставки_num'),
            ('Общая_сумма_доставки_по_акту', 'Общая_сумма_доставки_num'),
        ]
    },
    'm29.db': {
        'table': 'm29',
        'columns': [
            ('Объем_вида_работ', 'Объем_вида_работ_num'),
            ('Норма_расхода_мат-ла_по_виду_работ', 'Норма_расхода_num'),
            ('Кол-во_списанного_материала', 'Кол_во_списанного_num'),
            ('Цена_списанного_материала', 'Цена_списанного_num'),
            ('Стоимость_списанного_материала', 'Стоимость_списанного_num'),
        ]
    },
}

all_results = {}

for db_file, config in NORMALIZATIONS.items():
    db_path = f'{DATA_DIR}\\{db_file}'
    table = config['table']
    columns = config['columns']
    
    print(f"\n{'='*60}", flush=True)
    print(f"[NORMALIZE] {db_file} ({table})", flush=True)
    
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    
    # Get total rows
    cur.execute(f'SELECT COUNT(*) FROM {table}')
    total_rows = cur.fetchone()[0]
    print(f"  Total rows: {total_rows}", flush=True)
    
    db_results = []
    
    for src_col, tgt_col in columns:
        print(f"\n  --- {src_col} -> {tgt_col} ---", flush=True)
        
        # Check if target column already exists
        cur.execute(f'PRAGMA table_info({table})')
        existing_cols = [r[1] for r in cur.fetchall()]
        
        if tgt_col in existing_cols:
            print(f"    Column {tgt_col} already exists, dropping and re-adding", flush=True)
            # SQLite can't drop columns easily, so we'll just update
        else:
            # Add column
            try:
                cur.execute(f'ALTER TABLE {table} ADD COLUMN "{tgt_col}" REAL')
                conn.commit()
                print(f"    Added column {tgt_col}", flush=True)
            except sqlite3.OperationalError as e:
                if 'duplicate column' in str(e).lower():
                    print(f"    Column {tgt_col} already exists", flush=True)
                else:
                    raise
        
        # Count non-null source values
        cur.execute(f'SELECT COUNT(*) FROM {table} WHERE "{src_col}" IS NOT NULL AND "{src_col}" != ""')
        non_null_src = cur.fetchone()[0]
        print(f"    Source non-null: {non_null_src}", flush=True)
        
        # Sample some values to see format
        cur.execute(f'SELECT "{src_col}" FROM {table} WHERE "{src_col}" IS NOT NULL AND "{src_col}" != "" LIMIT 5')
        samples = [r[0] for r in cur.fetchall()]
        print(f"    Samples: {samples}", flush=True)
        
        # Update: replace spaces and commas, cast to REAL
        t0 = time.time()
        update_sql = f'''
            UPDATE {table} 
            SET "{tgt_col}" = CAST(
                REPLACE(REPLACE("{src_col}", ' ', ''), ',', '.') 
                AS REAL
            )
            WHERE "{src_col}" IS NOT NULL 
              AND "{src_col}" != ''
              AND "{src_col}" != '-'
        '''
        cur.execute(update_sql)
        conn.commit()
        elapsed = time.time() - t0
        updated = cur.rowcount
        print(f"    Updated: {updated} rows in {elapsed:.2f}s", flush=True)
        
        # Count successful conversions (non-null _num)
        cur.execute(f'SELECT COUNT(*) FROM {table} WHERE "{tgt_col}" IS NOT NULL')
        converted = cur.fetchone()[0]
        
        # Count where conversion resulted in 0 (possibly bad data)
        cur.execute(f'SELECT COUNT(*) FROM {table} WHERE "{tgt_col}" = 0')
        zeros = cur.fetchone()[0]
        
        # Count still null
        cur.execute(f'SELECT COUNT(*) FROM {table} WHERE "{tgt_col}" IS NULL')
        nulls = cur.fetchone()[0]
        
        print(f"    Converted: {converted}, Zeros: {zeros}, NULLs: {nulls}", flush=True)
        
        # Sample converted values
        cur.execute(f'SELECT "{src_col}", "{tgt_col}" FROM {table} WHERE "{tgt_col}" IS NOT NULL AND "{tgt_col}" > 0 LIMIT 3')
        conv_samples = cur.fetchall()
        for s in conv_samples:
            print(f"    Sample: '{s[0]}' -> {s[1]}", flush=True)
        
        # Create index on _num column
        idx_name = f'idx_{table}_{tgt_col}'
        try:
            cur.execute(f'CREATE INDEX IF NOT EXISTS "{idx_name}" ON {table}("{tgt_col}")')
            conn.commit()
            print(f"    Index created: {idx_name}", flush=True)
        except Exception as e:
            print(f"    [WARN] Index error: {e}", flush=True)
        
        db_results.append({
            'source': src_col,
            'target': tgt_col,
            'total': total_rows,
            'non_null_src': non_null_src,
            'converted': converted,
            'zeros': zeros,
            'nulls': nulls,
            'time': elapsed
        })
    
    conn.close()
    all_results[db_file] = db_results

# Summary
print(f"\n{'='*60}", flush=True)
print("[SUMMARY] Normalization Results:", flush=True)
for db_file, results in all_results.items():
    print(f"\n  {db_file}:", flush=True)
    for r in results:
        pct = r['converted'] / r['total'] * 100 if r['total'] > 0 else 0
        print(f"    {r['source']:40s} -> {r['target']:30s}: "
              f"{r['converted']:6d}/{r['total']:6d} ({pct:5.1f}%) | "
              f"nulls={r['nulls']:6d} zeros={r['zeros']:5d} | "
              f"{r['time']:.2f}s", flush=True)

print("\n[DONE] Etap 0.2 complete!", flush=True)
