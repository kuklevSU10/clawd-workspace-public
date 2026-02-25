# -*- coding: utf-8 -*-
"""Create a test VOR Excel file for vor_vs_bim testing."""
import sys
sys.stdout.reconfigure(encoding='utf-8')

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
except ImportError:
    print("openpyxl not installed. Run: pip install openpyxl")
    sys.exit(1)

import os

OUT_PATH = r"C:\Users\kuklev.d.s\clawd\tools\test_vor_sample.xlsx"

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "ВОР"

# Header style
header_font = Font(bold=True, color="FFFFFF")
header_fill = PatternFill(fill_type="solid", fgColor="2F5496")

# Write header row (row 1 — intentionally left blank to test skip logic)
ws.append(["", "", "", ""])  # blank row 1

# Header row (row 2)
headers = ["Наименование работ", "Ед. изм.", "Объём", "Примечание"]
ws.append(headers)
for col_idx, h in enumerate(headers, start=1):
    cell = ws.cell(row=2, column=col_idx)
    cell.font = header_font
    cell.fill = header_fill
    cell.alignment = Alignment(horizontal="center", wrap_text=True)

# Data rows — 5 positions
rows = [
    ("Кирпичная кладка наружных стен",       "м3",  456.7,  ""),
    ("Монолитные железобетонные перекрытия",  "м3",  312.5,  ""),
    ("Устройство кровли из металлочерепицы",  "м2",  890.0,  ""),
    ("Остекление фасадов алюминиевым профилем","м2",  245.3,  ""),
    ("Монтаж вентиляционных каналов",          "п.м", 186.0,  ""),
]

for row_data in rows:
    ws.append(list(row_data))

# Cosmetic: set column widths
ws.column_dimensions["A"].width = 50
ws.column_dimensions["B"].width = 12
ws.column_dimensions["C"].width = 12
ws.column_dimensions["D"].width = 30

wb.save(OUT_PATH)
print("[OK] Created:", OUT_PATH)
print("[OK] Rows: header at row 2, data rows 3-7 (5 positions)")
