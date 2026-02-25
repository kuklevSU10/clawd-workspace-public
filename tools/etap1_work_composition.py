import duckdb
import json
import os

AVR = "C:/Users/kuklev.d.s/Downloads/Лосев/АВР.csv"
DB = r"C:\Users\kuklev.d.s\clawd\tools\prices.duckdb"
CHECKPOINT = r"C:\Users\kuklev.d.s\clawd\tools\vor_checkpoint.json"

# Load checkpoint
cp = {}
if os.path.exists(CHECKPOINT):
    with open(CHECKPOINT) as f:
        cp = json.load(f)

if cp.get("etap1"):
    print("ЭТАП 1 уже выполнен, пропускаем")
else:
    print("Запускаем ЭТАП 1: создание work_composition...")
    con = duckdb.connect(DB)
    
    # Check AVR file
    print(f"Проверяем файл: {AVR}")
    sample = con.execute(f"""
        SELECT * FROM read_csv_auto('{AVR}', delim=';', header=true, ignore_errors=true) LIMIT 3
    """).fetchall()
    cols = con.execute(f"""
        SELECT column_name FROM information_schema.columns 
        WHERE table_name = '__temp'
    """)
    # Get column names from sample query
    desc = con.execute(f"""
        DESCRIBE SELECT * FROM read_csv_auto('{AVR}', delim=';', header=true, ignore_errors=true) LIMIT 1
    """).fetchall()
    print("Колонки CSV:", [d[0] for d in desc])
    
    print("Создаём work_composition (может занять несколько минут)...")
    con.execute("DROP TABLE IF EXISTS work_composition")
    con.execute(f"""
        CREATE TABLE work_composition AS
        SELECT
            "Вид работ" AS work_name,
            "Вид работ.1" AS work_category,
            "Ед.изм.работ" AS work_unit,
            "Материал" AS material_name,
            "Единица измерения материала" AS material_unit,
            ROUND(MEDIAN(TRY_CAST(REPLACE("Норма расхода мат-ла",',','.') AS DOUBLE)),4) AS median_norm,
            COUNT(*) AS records
        FROM read_csv_auto('{AVR}', delim=';', header=true, ignore_errors=true)
        WHERE YEAR(TRY_CAST("Дата" AS DATE)) = 2025
          AND "Материал" IS NOT NULL AND "Материал" != ''
          AND "Вид работ" IS NOT NULL
        GROUP BY 1,2,3,4,5
        ORDER BY work_name, records DESC
    """)
    
    cnt = con.execute("SELECT COUNT(*) FROM work_composition").fetchone()[0]
    print(f"work_composition создана: {cnt} строк")
    
    # Create work_names
    con.execute("DROP TABLE IF EXISTS work_names")
    con.execute("CREATE TABLE work_names AS SELECT DISTINCT work_name, work_unit FROM work_composition")
    
    names_cnt = con.execute("SELECT COUNT(*) FROM work_names").fetchone()[0]
    print(f"work_names создана: {names_cnt} уникальных видов работ")
    
    con.close()
    
    # Save checkpoint
    cp["etap1"] = True
    with open(CHECKPOINT, "w", encoding="utf-8") as f:
        json.dump(cp, f, ensure_ascii=False, indent=2)
    print("Checkpoint сохранён: etap1=true")

print("ЭТАП 1 завершён!")
