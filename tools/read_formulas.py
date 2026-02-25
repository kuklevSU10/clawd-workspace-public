"""
Читает Расчет 1 с формулами для понимания структуры
"""
import json, requests, sys
import os

SPREADSHEET_ID = "1FkMGiiF_ekfkx-AFxe3oZF4pzGYVlYHfKH1cgWnr4hE"
CREDS_PATH = r"C:\Users\kuklev.d.s\clawd\.gworkspace\.gworkspace-credentials.json"

def get_token():
    with open(CREDS_PATH) as f: return json.load(f)["access_token"]

def api_get(path, token, params=None):
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{SPREADSHEET_ID}{path}"
    hdrs = {"Authorization": f"Bearer {token}"}
    return requests.get(url, headers=hdrs, params=params)

token = get_token()

# Читаем строки 9-30 из Расчет 1 С ФОРМУЛАМИ
print("=== ЗАГОЛОВКИ (строки 9-12) ===")
r = api_get("/values/%D0%A0%D0%B0%D1%81%D1%87%D0%B5%D1%82%201%20!A9:AR12", token,
            params={"valueRenderOption": "FORMULA"})
if r.status_code == 200:
    for i, row in enumerate(r.json().get("values", []), start=9):
        print(f"Row {i}: {row[:20]}")
else:
    print(f"ERROR: {r.status_code} {r.text[:200]}")

print("\n=== ДАННЫЕ строки 13-40 (формулы) ===")
# Используем urlencoded название листа
import urllib.parse
sheet = urllib.parse.quote("Расчет 1 !A13:AR40")
r = api_get(f"/values/{sheet}", token, params={"valueRenderOption": "FORMULA"})
if r.status_code == 200:
    rows = r.json().get("values", [])
    for i, row in enumerate(rows, start=13):
        col_e = row[4] if len(row) > 4 else ""  # Тип (Заказчик/суб-раб...)
        col_f = row[5] if len(row) > 5 else ""  # Наименование
        col_k = row[10] if len(row) > 10 else "" # Кол-во
        col_l = row[11] if len(row) > 11 else "" # Откуда стоимость
        col_m = row[12] if len(row) > 12 else "" # Наименование работ
        print(f"Row {i} [{col_e}]: F={col_f[:40]} | K={str(col_k)[:30]} | L={str(col_l)[:40]} | M={str(col_m)[:40]}")
else:
    print(f"ERROR: {r.status_code} {r.text[:200]}")
