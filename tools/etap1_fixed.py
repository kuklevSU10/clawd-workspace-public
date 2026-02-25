import duckdb, json, os

AVR = "C:/Users/kuklev.d.s/Downloads/Лосев/АВР.csv"
DB = r"C:\Users\kuklev.d.s\clawd\tools\prices.duckdb"
CHECKPOINT = r"C:\Users\kuklev.d.s\clawd\tools\vor_checkpoint.json"

cp = {}
if os.path.exists(CHECKPOINT):
    with open(CHECKPOINT) as f: cp = json.load(f)

if cp.get("etap1"):
    print("etap1 already done, skip")
else:
    con = duckdb.connect(DB)
    print("Building work_composition 2025...")
    con.execute("DROP TABLE IF EXISTS work_composition")
    # Норма расхода может быть BIGINT - кастуем в VARCHAR перед REPLACE
    con.execute("""
        CREATE TABLE work_composition AS
        SELECT
            "Вид работ" AS work_name,
            "Вид работ.1" AS work_category,
            "Ед.изм.работ" AS work_unit,
            "Материал" AS material_name,
            "Единица измерения материала" AS material_unit,
            ROUND(MEDIAN(TRY_CAST(
                REPLACE(CAST("Норма расхода мат-ла" AS VARCHAR), ',', '.') AS DOUBLE
            )), 4) AS median_norm,
            COUNT(*) AS records
        FROM read_csv_auto('""" + AVR + """', delim=';', header=true, ignore_errors=true)
        WHERE YEAR(TRY_CAST("Дата" AS DATE)) = 2025
          AND "Материал" IS NOT NULL AND "Материал" != ''
          AND "Вид работ" IS NOT NULL
        GROUP BY 1,2,3,4,5
        ORDER BY work_name, records DESC
    """)
    cnt = con.execute("SELECT COUNT(*) FROM work_composition").fetchone()[0]
    print(f"work_composition: {cnt} rows")

    con.execute("DROP TABLE IF EXISTS work_names")
    con.execute("CREATE TABLE work_names AS SELECT DISTINCT work_name, work_unit FROM work_composition")
    n = con.execute("SELECT COUNT(*) FROM work_names").fetchone()[0]
    print(f"work_names: {n} unique works")
    con.close()

    cp["etap1"] = True
    with open(CHECKPOINT, "w", encoding="utf-8") as f: json.dump(cp, f)
    print("DONE etap1, checkpoint saved")
