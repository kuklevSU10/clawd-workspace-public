"""
Читает формулы цен из Расчет 1 строки 13-45
"""
import json, requests, urllib.parse

SPREADSHEET_ID = "1FkMGiiF_ekfkx-AFxe3oZF4pzGYVlYHfKH1cgWnr4hE"
CREDS_PATH = r"C:\Users\kuklev.d.s\clawd\.gworkspace\.gworkspace-credentials.json"

def get_token():
    with open(CREDS_PATH) as f: return json.load(f)["access_token"]

def api_get(path, token, params=None):
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{SPREADSHEET_ID}{path}"
    return requests.get(url, headers={"Authorization": f"Bearer {token}"}, params=params)

token = get_token()

# Читаем колонки P-AR строки 13-45 с ФОРМУЛАМИ
sheet = urllib.parse.quote("Расчет 1 !A13:AR45")
r = api_get(f"/values/{sheet}", token, params={"valueRenderOption": "FORMULA"})
rows = r.json().get("values", [])

print("=== АНАЛИЗ ФОРМУЛ ЦЕН (строки 13-45) ===")
for i, row in enumerate(rows, start=13):
    col_e = row[4] if len(row) > 4 else ""   # E - тип
    col_m = row[12] if len(row) > 12 else ""  # M - наименование
    col_p = row[15] if len(row) > 15 else ""  # P - ед.изм
    col_q = row[16] if len(row) > 16 else ""  # Q - кол-во ГП
    col_r = row[17] if len(row) > 17 else ""  # R - коэф
    col_s = row[18] if len(row) > 18 else ""  # S - объём
    col_t = row[19] if len(row) > 19 else ""  # T - цена за ед
    col_u = row[20] if len(row) > 20 else ""  # U
    col_v = row[21] if len(row) > 21 else ""  # V
    col_w = row[22] if len(row) > 22 else ""  # W
    col_x = row[23] if len(row) > 23 else ""  # X
    col_y = row[24] if len(row) > 24 else ""  # Y
    col_z = row[25] if len(row) > 25 else ""  # Z

    if any([col_t, col_u, col_v, col_w, col_x, col_y, col_z]):
        print(f"\nRow {i} [{col_e}]: {str(col_m)[:40]}")
        print(f"  P(ед)={col_p} | Q(кол ГП)={str(col_q)[:20]} | R(коэф)={str(col_r)[:20]} | S(объём)={str(col_s)[:25]}")
        print(f"  T(цена)={str(col_t)[:40]} | U={str(col_u)[:30]} | V={str(col_v)[:30]}")
        print(f"  W={str(col_w)[:30]} | X={str(col_x)[:30]} | Y={str(col_y)[:30]} | Z={str(col_z)[:30]}")
