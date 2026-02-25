# -*- coding: utf-8 -*-
"""Check cell indent levels in the Excel sheet."""
import openpyxl

XLSX_PATH = r"C:\Users\kuklev.d.s\Downloads\тест\2025-12-16 _Разбивка стоимости работ (корр.5) _этап 1 (ПОС, коробка, кладка).xlsx"
SHEET_NAME = "ВОР (корр.5) Этап 1"

wb = openpyxl.load_workbook(XLSX_PATH, data_only=True)
ws = wb[SHEET_NAME]

out_path = r"C:\Users\kuklev.d.s\clawd\projects\bim-vor\vor_sections\indent_check.txt"
with open(out_path, "w", encoding="utf-8") as f:
    for row_idx in range(5, 272):
        cell_b = ws.cell(row=row_idx, column=2)
        cell_c = ws.cell(row=row_idx, column=3)
        cell_d = ws.cell(row=row_idx, column=4)
        
        name = str(cell_b.value or "").strip()[:50]
        unit = str(cell_c.value or "").strip()
        qty  = str(cell_d.value or "").strip()
        
        indent = 0
        if cell_b.alignment and cell_b.alignment.indent:
            indent = int(cell_b.alignment.indent)
        
        if name:
            line = "Row {:3d} | indent={} | unit={:8s} | qty={:10s} | {}".format(
                row_idx, indent, unit, qty, name)
            f.write(line + "\n")

wb.close()
print("Done:", out_path)
