# -*- coding: utf-8 -*-
import openpyxl
import sys

xlsx_path = r"C:\Users\kuklev.d.s\Downloads\тест\2025-12-16 _Разбивка стоимости работ (корр.5) _этап 1 (ПОС, коробка, кладка).xlsx"
sheet_name = "ВОР (корр.5) Этап 1"

wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
ws = wb[sheet_name]

print("Sheet:", sheet_name, flush=True)
print("Max row:", ws.max_row, flush=True)
print("Max col:", ws.max_column, flush=True)
print(flush=True)
print("First 30 rows preview:", flush=True)

for i, row in enumerate(ws.iter_rows(min_row=1, max_row=30, values_only=True), 1):
    # show col1..col7
    cols = [str(c)[:40] if c is not None else "" for c in row[:7]]
    print(f"Row {i:3d}: {cols}", flush=True)

wb.close()
