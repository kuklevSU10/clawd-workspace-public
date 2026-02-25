import openpyxl
import json
import os

LOG_PATH = r"C:\Users\kuklev.d.s\clawd\tools\inspect_209.txt"

def log(msg=""):
    with open(LOG_PATH, 'a', encoding='utf-8') as f:
        f.write(msg + "\n")

log("=== Inspecting 209 files ===\n")

files_209 = [
    r"C:\Users\kuklev.d.s\Downloads\209. ЖК Адмирала Макарова Секция 1.7-1.10.xlsx",
    r"C:\Users\kuklev.d.s\Downloads\209. ЖК Адмирала Макарова Секция 1.1-1.6 (1).xlsx",
]

for xlsx_path in files_209:
    filename = os.path.basename(xlsx_path)
    log(f"\n--- {filename} ---")
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    log(f"Sheets: {wb.sheetnames}")

    # Check each sheet - look for one with "Разделитель" in col F
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        found_razdelitel = False
        for row_idx, row in enumerate(ws.iter_rows(min_row=8, max_row=50, values_only=True), start=8):
            row = list(row)
            while len(row) < 10:
                row.append(None)
            f_val = str(row[5]).strip() if row[5] is not None else ''
            if 'разделитель' in f_val.lower():
                found_razdelitel = True
                break
        if found_razdelitel:
            log(f"  Sheet '{sheet_name}': HAS Разделитель")
            # Show rows 7-20
            log(f"  Rows 7-20:")
            for row_idx, row in enumerate(ws.iter_rows(min_row=7, max_row=20, values_only=True), start=7):
                row = list(row)
                while len(row) < 28:
                    row.append(None)
                vals = [str(v)[:20] if v is not None else '' for v in row[:28]]
                log(f"    Row {row_idx}: {vals}")
        else:
            log(f"  Sheet '{sheet_name}': no Разделитель found")
    wb.close()

log("\n=== DONE ===")
print("Done. See inspect_209.txt")
