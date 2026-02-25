"""
Смотрит первые строки CSV и делает агрегацию цен — БЕЗ загрузки всего файла
"""
import duckdb, sys

FOLDER = r"C:\Users\kuklev.d.s\Downloads\Лосев"

con = duckdb.connect()  # in-memory, ничего не сохраняем

# Функция чтения с авто-определением разделителя
def preview(name, path, query=None, limit=5):
    print(f"\n{'='*60}")
    print(f"FILE: {name}")
    try:
        # Первые строки
        rows = con.execute(f"""
            SELECT * FROM read_csv_auto('{path.replace(chr(92),"/")}',
                delim=';', header=true, ignore_errors=true)
            LIMIT {limit}
        """).fetchdf()
        print(f"Колонки: {list(rows.columns)}")
        print(rows.to_string(max_colwidth=30))

        # Если есть доп запрос
        if query:
            print(f"\n--- {query[0]} ---")
            result = con.execute(query[1].replace("{path}", path.replace(chr(92),"/"))).fetchdf()
            print(result.to_string(max_colwidth=40))
    except Exception as e:
        print(f"ERROR: {e}")

# 1. Материалы (поступление) — закупочные цены
preview(
    "Материалы (поступление)",
    f"{FOLDER}\\Материалы (поступление).csv",
    (
        "Топ-20 материалов по средней цене",
        """SELECT "Номенклатура", "Ед.изм.", 
               ROUND(AVG(TRY_CAST("Цена" AS DOUBLE)), 2) AS avg_price,
               COUNT(*) AS cnt
           FROM read_csv_auto('{path}', delim=';', header=true, ignore_errors=true)
           WHERE "Цена" IS NOT NULL AND TRY_CAST("Цена" AS DOUBLE) > 0
           GROUP BY 1,2 ORDER BY cnt DESC LIMIT 20"""
    )
)

# 2. АВР — цены работ
preview(
    "АВР",
    f"{FOLDER}\\АВР.csv",
    (
        "Топ-20 видов работ по средней цене",
        """SELECT "Вид работ", "Ед.изм.работ",
               ROUND(AVG(TRY_CAST("Цена работ с коэффициентом" AS DOUBLE)), 2) AS avg_price,
               COUNT(*) AS cnt
           FROM read_csv_auto('{path}', delim=';', header=true, ignore_errors=true)
           WHERE "Цена работ с коэффициентом" IS NOT NULL 
             AND TRY_CAST("Цена работ с коэффициентом" AS DOUBLE) > 0
           GROUP BY 1,2 ORDER BY cnt DESC LIMIT 20"""
    )
)
