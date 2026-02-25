import openpyxl, sys, json

path = r"C:\Users\kuklev.d.s\Downloads\249. ЖК Дом Горизонтов (TOUCH).xlsx"
wb = openpyxl.load_workbook(path, read_only=True, data_only=True)

out = []
out.append(f"Файл: {path}")
out.append(f"Листы: {wb.sheetnames}\n")

for sheet_name in wb.sheetnames[:3]:
    ws = wb[sheet_name]
    out.append(f"=== Лист: {sheet_name} ===")
    rows = list(ws.iter_rows(values_only=True))
    out.append(f"Строк: {len(rows)}, Столбцов: {ws.max_column}")
    out.append("Первые 15 строк:")
    for i, row in enumerate(rows[:15]):
        vals = [str(v)[:30] if v is not None else "" for v in row]
        out.append(f"  [{i+1:3}] {' | '.join(v.ljust(30) for v in vals[:8])}")
    out.append("")
    # Первые непустые строки после заголовка
    out.append("Строки 16-35:")
    for i, row in enumerate(rows[15:35], start=16):
        vals = [str(v)[:30] if v is not None else "" for v in row]
        out.append(f"  [{i:3}] {' | '.join(v.ljust(30) for v in vals[:8])}")
    out.append("")
    break  # только первый лист

with open(r"C:\Users\kuklev.d.s\clawd\tools\peek_result.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(out))

import builtins; builtins.print("OK")
