import openpyxl
import sys
import io

# Force stdout UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

xlsx_path = r"C:\Users\kuklev.d.s\Downloads\249. ЖК Дом Горизонтов (TOUCH).xlsx"

print("Loading workbook...", flush=True)
wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
print(f"Sheets: {wb.sheetnames}", flush=True)

# Find the data sheet
data_sheet = None
for name in wb.sheetnames:
    nl = name.lower()
    if "расчет" in nl or "смр" in nl or "авр" in nl or "расч" in nl:
        data_sheet = name
        break

if not data_sheet:
    data_sheet = wb.sheetnames[0]

print(f"Using sheet: '{data_sheet}'", flush=True)
ws = wb[data_sheet]

print("\n--- Rows 7-20 (header + first data) ---", flush=True)
for row_idx, row in enumerate(ws.iter_rows(min_row=7, max_row=20, values_only=True), start=7):
    vals = [str(v)[:25] if v is not None else '' for v in row[:28]]
    print(f"Row {row_idx}: {vals}", flush=True)

print("\n--- Rows 498-510 ---", flush=True)
for row_idx, row in enumerate(ws.iter_rows(min_row=498, max_row=510, values_only=True), start=498):
    vals = [str(v)[:25] if v is not None else '' for v in row[:28]]
    print(f"Row {row_idx}: {vals}", flush=True)

wb.close()
print("\nDone.", flush=True)
