import openpyxl
import os

LOG = r"C:\Users\kuklev.d.s\clawd\tools\check209_17.txt"
log_f = open(LOG, 'w', encoding='utf-8')

def log(msg=""):
    log_f.write(msg + "\n")
    log_f.flush()

xlsx_path = r"C:\Users\kuklev.d.s\Downloads\209. ЖК Адмирала Макарова Секция 1.7-1.10.xlsx"
wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
log(f"Sheets: {wb.sheetnames}")

# Check "Расчет" sheet - look for Заказчик with work_type
ws = wb["Расчет"]
log("\nSearching for 'Заказчик' rows with work_type in 'Расчет' sheet...")

count_zakazchik = 0
first_10_zakazchik = []

for row_idx, row in enumerate(ws.iter_rows(min_row=8, max_row=1000, values_only=True), start=8):
    row = list(row)
    while len(row) < 28:
        row.append(None)

    f_val = str(row[5]).strip() if row[5] is not None else ''
    g_val = str(row[6]).strip() if row[6] is not None else ''
    m_val = str(row[12]).strip() if row[12] is not None else ''

    if f_val.lower() == 'заказчик' and g_val and m_val:
        count_zakazchik += 1
        if count_zakazchik <= 10:
            first_10_zakazchik.append(f"Row {row_idx}: F={f_val}, G={g_val[:30]}, M={m_val[:40]}")

log(f"Total 'Заказчик' with work_type: {count_zakazchik}")
log("First 10:")
for s in first_10_zakazchik:
    log(f"  {s}")

# Also check first actual rows
log("\nRows 7-20 of 'Расчет':")
for row_idx, row in enumerate(ws.iter_rows(min_row=7, max_row=20, values_only=True), start=7):
    row = list(row)
    while len(row) < 28:
        row.append(None)
    vals = [str(v)[:20] if v is not None else '' for v in row[:28]]
    log(f"  Row {row_idx}: {vals}")

wb.close()
log("\nDone.")
log_f.close()
print("Done. See check209_17.txt")
