import json, requests, urllib.parse, time

SPREADSHEET_ID = "1FkMGiiF_ekfkx-AFxe3oZF4pzGYVlYHfKH1cgWnr4hE"
CREDS_PATH = r"C:\Users\kuklev.d.s\clawd\.gworkspace\.gworkspace-credentials.json"

with open(CREDS_PATH) as f: token = json.load(f)["access_token"]

enc = urllib.parse.quote("'Расчет 1 '!A13:AR30")
r = requests.get(
    f"https://sheets.googleapis.com/v4/spreadsheets/{SPREADSHEET_ID}/values/{enc}",
    headers={"Authorization": f"Bearer {token}"},
    params={"valueRenderOption": "FORMULA"}
)
rows = r.json().get("values", [])
for i, row in enumerate(rows, start=13):
    print(f"Row {i} len={len(row)}")
    for j, v in enumerate(row[:25]):
        if v: print(f"  col {j} ({chr(65+j)}): {repr(v)[:60]}")
    print()
