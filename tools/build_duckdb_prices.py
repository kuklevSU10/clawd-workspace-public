"""
Строит агрегированный справочник цен из CSV в DuckDB
Работает как потоковый SQL — в память грузит только результат
"""
import duckdb, time, os

FOLDER = r"C:\Users\kuklev.d.s\Downloads\Лосев"
DB_PATH = r"C:\Users\kuklev.d.s\clawd\tools\prices.duckdb"
CHECKPOINT = r"C:\Users\kuklev.d.s\clawd\tools\duckdb_build_checkpoint.json"

AVR  = f"{FOLDER}/АВР.csv".replace("\\", "/")
MAT  = f"{FOLDER}/Материалы (поступление).csv".replace("\\", "/")
M29  = f"{FOLDER}/М29.csv".replace("\\", "/")

def log(msg): print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def main():
    import json
    cp = {}
    if os.path.exists(CHECKPOINT):
        with open(CHECKPOINT) as f: cp = json.load(f)

    con = duckdb.connect(DB_PATH)
    log(f"DuckDB: {DB_PATH}")

    # --- 1. Цены РАБОТ из АВР ---
    if "avr_prices" not in cp:
        log("Building work_prices from АВР (4.8GB)...")
        log("  Running aggregation query (may take 2-5 min)...")
        con.execute("DROP TABLE IF EXISTS work_prices")
        con.execute(f"""
            CREATE TABLE work_prices AS
            SELECT
                "Вид работ"                          AS work_name,
                "Вид работ.1"                        AS work_category,
                "Ед.изм.работ"                       AS unit,
                ROUND(AVG(TRY_CAST(REPLACE("Цена работ с коэффициентом", ',', '.') AS DOUBLE)), 2) AS avg_price,
                ROUND(MEDIAN(TRY_CAST(REPLACE("Цена работ с коэффициентом", ',', '.') AS DOUBLE)), 2) AS median_price,
                ROUND(MAX(TRY_CAST(REPLACE("Цена работ с коэффициентом", ',', '.') AS DOUBLE)), 2) AS max_price,
                COUNT(*) AS records,
                MAX("Дата") AS last_date
            FROM read_csv_auto('{AVR}', delim=';', header=true, ignore_errors=true)
            WHERE "Цена работ с коэффициентом" IS NOT NULL
              AND TRY_CAST(REPLACE("Цена работ с коэффициентом", ',', '.') AS DOUBLE) > 0
              AND "Вид работ" IS NOT NULL
              AND YEAR(TRY_CAST("Дата" AS DATE)) = 2025
            GROUP BY 1, 2, 3
            ORDER BY records DESC
        """)
        cnt = con.execute("SELECT COUNT(*) FROM work_prices").fetchone()[0]
        log(f"  work_prices: {cnt:,} rows")
        cp["avr_prices"] = cnt
        with open(CHECKPOINT, "w") as f: json.dump(cp, f)
    else:
        log(f"SKIP work_prices (already built: {cp['avr_prices']} rows)")

    # --- 2. Цены МАТЕРИАЛОВ из Материалы (поступление) ---
    if "mat_prices" not in cp:
        log("Building material_prices from Материалы (1GB)...")
        con.execute("DROP TABLE IF EXISTS material_prices")
        con.execute(f"""
            CREATE TABLE material_prices AS
            SELECT
                "Номенклатура"          AS material_name,
                "Ед.изм."               AS unit,
                "Группа материалов"     AS category,
                ROUND(AVG(TRY_CAST(REPLACE("Цена", ',', '.') AS DOUBLE)), 2) AS avg_price,
                ROUND(MEDIAN(TRY_CAST(REPLACE("Цена", ',', '.') AS DOUBLE)), 2) AS median_price,
                ROUND(MAX(TRY_CAST(REPLACE("Цена", ',', '.') AS DOUBLE)), 2) AS max_price,
                COUNT(*) AS records,
                MAX("Дата") AS last_date
            FROM read_csv_auto('{MAT}', delim=';', header=true, ignore_errors=true)
            WHERE "Цена" IS NOT NULL
              AND TRY_CAST(REPLACE("Цена", ',', '.') AS DOUBLE) > 0
              AND "Номенклатура" IS NOT NULL
              AND YEAR(TRY_CAST("Дата" AS DATE)) = 2025
            GROUP BY 1, 2, 3
            ORDER BY records DESC
        """)
        cnt = con.execute("SELECT COUNT(*) FROM material_prices").fetchone()[0]
        log(f"  material_prices: {cnt:,} rows")
        cp["mat_prices"] = cnt
        with open(CHECKPOINT, "w") as f: json.dump(cp, f)
    else:
        log(f"SKIP material_prices (already built: {cp['mat_prices']} rows)")

    # --- 3. Итоговая статистика ---
    tables = con.execute("SHOW TABLES").fetchall()
    log(f"\n=== DuckDB готов ===")
    for t in tables:
        cnt = con.execute(f'SELECT COUNT(*) FROM "{t[0]}"').fetchone()[0]
        log(f"  {t[0]}: {cnt:,} rows")

    db_size = os.path.getsize(DB_PATH) / 1024 / 1024
    log(f"\nРазмер DuckDB файла: {db_size:.1f} MB")

    # Показываем примеры
    log("\nПример work_prices (топ-5):")
    rows = con.execute("SELECT work_name, unit, median_price, records FROM work_prices ORDER BY records DESC LIMIT 5").fetchdf()
    print(rows.to_string())

    log("\nПример material_prices (топ-5):")
    rows = con.execute("SELECT material_name, unit, median_price, records FROM material_prices ORDER BY records DESC LIMIT 5").fetchdf()
    print(rows.to_string())

    con.close()
    log("\nГотово!")

if __name__ == "__main__":
    main()
