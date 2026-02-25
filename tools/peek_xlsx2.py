import openpyxl

path = r"C:\Users\kuklev.d.s\Downloads\249. ЖК Дом Горизонтов (TOUCH).xlsx"
wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
ws = wb["Расчет СМР"]

out = []
rows = list(ws.iter_rows(values_only=True))

# Заголовки (строка 7)
hdr = rows[6]
out.append("ЗАГОЛОВКИ (строка 7):")
for i, v in enumerate(hdr):
    if v is not None:
        out.append(f"  Col {chr(65+i) if i<26 else i}: {str(v)[:60]}")

out.append("\n--- Строки 100-130 (ищем реальные данные): ---")
for i, row in enumerate(rows[99:130], start=100):
    vals = [str(v)[:25] if v is not None else "" for v in row[:14]]
    if any(v.strip() for v in vals):
        out.append(f"[{i:4}] " + " | ".join(v.ljust(25) for v in vals))

out.append("\n--- Строки 200-220: ---")
for i, row in enumerate(rows[199:220], start=200):
    vals = [str(v)[:25] if v is not None else "" for v in row[:14]]
    if any(v.strip() for v in vals):
        out.append(f"[{i:4}] " + " | ".join(v.ljust(25) for v in vals))

out.append("\n--- Строки 500-520: ---")
for i, row in enumerate(rows[499:520], start=500):
    vals = [str(v)[:25] if v is not None else "" for v in row[:14]]
    if any(v.strip() for v in vals):
        out.append(f"[{i:4}] " + " | ".join(v.ljust(25) for v in vals))

with open(r"C:\Users\kuklev.d.s\clawd\tools\peek_result2.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(out))

import builtins; builtins.print("OK")
