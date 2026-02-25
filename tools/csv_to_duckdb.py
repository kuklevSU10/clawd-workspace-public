"""
Загружает CSV файлы из папки в DuckDB
Устойчив к прерываниям — checkpoint на каждом файле
Запуск: python csv_to_duckdb.py "C:\path\to\csv\folder"
"""
import sys, os, json, glob, time

CHECKPOINT = r"C:\Users\kuklev.d.s\clawd\tools\duckdb_load_checkpoint.json"
DB_PATH    = r"C:\Users\kuklev.d.s\clawd\tools\prices.duckdb"

def log(msg):
    ts = time.strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)

def load_checkpoint():
    if os.path.exists(CHECKPOINT):
        with open(CHECKPOINT) as f: return json.load(f)
    return {"done": [], "errors": []}

def save_checkpoint(cp):
    with open(CHECKPOINT, "w") as f: json.dump(cp, f, indent=2)

def main():
    if len(sys.argv) < 2:
        print("Usage: python csv_to_duckdb.py <folder_with_csv>")
        # Попробуем найти CSV сами
        candidates = [
            r"C:\Users\kuklev.d.s\Downloads",
            r"C:\Users\kuklev.d.s\Desktop",
            r"C:\Users\kuklev.d.s\Documents",
        ]
        for c in candidates:
            csvs = glob.glob(os.path.join(c, "**", "*.csv"), recursive=True)
            if csvs:
                print(f"Found CSVs in {c}: {len(csvs)} files")
        print("\nЖду путь к папке. Запусти с аргументом:")
        print('  python csv_to_duckdb.py "C:\\path\\to\\folder"')
        return

    folder = sys.argv[1]
    if not os.path.exists(folder):
        print(f"Folder not found: {folder}")
        return

    # Ищем CSV файлы
    csv_files = sorted(glob.glob(os.path.join(folder, "*.csv")))
    if not csv_files:
        csv_files = sorted(glob.glob(os.path.join(folder, "**", "*.csv"), recursive=True))

    log(f"Found {len(csv_files)} CSV files in {folder}")

    try:
        import duckdb
    except ImportError:
        log("Installing duckdb...")
        import subprocess
        subprocess.run([sys.executable, "-m", "pip", "install", "duckdb"], check=True)
        import duckdb

    import pandas as pd

    try:
        import pandas as pd
    except ImportError:
        import subprocess
        subprocess.run([sys.executable, "-m", "pip", "install", "pandas"], check=True)
        import pandas as pd

    cp = load_checkpoint()
    done_set = set(cp["done"])

    log(f"Already loaded: {len(done_set)} tables")
    log(f"To load: {len(csv_files) - len(done_set)} tables")

    con = duckdb.connect(DB_PATH)

    for csv_path in csv_files:
        table_name = os.path.splitext(os.path.basename(csv_path))[0]
        # Убираем спецсимволы из имени таблицы
        safe_name = "".join(c if c.isalnum() or c == "_" else "_" for c in table_name)

        if csv_path in done_set:
            log(f"SKIP {table_name} (already loaded)")
            continue

        file_size_mb = os.path.getsize(csv_path) / 1024 / 1024
        log(f"Loading {table_name} ({file_size_mb:.1f} MB)...")

        try:
            # Удаляем старую таблицу если есть
            con.execute(f'DROP TABLE IF EXISTS "{safe_name}"')

            # DuckDB читает CSV напрямую без pandas для больших файлов
            con.execute(f"""
                CREATE TABLE "{safe_name}" AS
                SELECT * FROM read_csv_auto('{csv_path.replace(chr(92), "/")}',
                    header=true,
                    ignore_errors=true,
                    max_line_size=1048576)
            """)

            row_count = con.execute(f'SELECT COUNT(*) FROM "{safe_name}"').fetchone()[0]
            log(f"  OK: {row_count:,} rows -> table '{safe_name}'")

            cp["done"].append(csv_path)
            save_checkpoint(cp)

        except Exception as e:
            log(f"  ERROR: {e}")
            cp["errors"].append({"file": csv_path, "error": str(e)})
            save_checkpoint(cp)
            continue

    # Итоговый список таблиц
    tables = con.execute("SHOW TABLES").fetchall()
    log(f"\n=== DuckDB готов: {len(tables)} таблиц ===")
    for t in tables:
        count = con.execute(f'SELECT COUNT(*) FROM "{t[0]}"').fetchone()[0]
        log(f"  {t[0]}: {count:,} rows")

    con.close()
    log(f"\nФайл базы: {DB_PATH}")
    log("Готово!")

if __name__ == "__main__":
    main()
