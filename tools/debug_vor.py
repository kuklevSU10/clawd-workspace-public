import json, requests, urllib.parse

SPREADSHEET_ID = "1FkMGiiF_ekfkx-AFxe3oZF4pzGYVlYHfKH1cgWnr4hE"
with open(r"C:\Users\kuklev.d.s\clawd\.gworkspace\.gworkspace-credentials.json") as f:
    token = json.load(f)["access_token"]

enc = urllib.parse.quote("'ВОР заказчика'!A1:N30")
r = requests.get(
    f"https://sheets.googleapis.com/v4/spreadsheets/{SPREADSHEET_ID}/values/{enc}",
    headers={"Authorization": f"Bearer {token}"},
    params={"valueRenderOption": "FORMATTED_VALUE"}
)
rows = r.json().get("values", [])
for i, row in enumerate(rows, 1):
    cols = {j: repr(v)[:40] for j, v in enumerate(row) if v}
    print(f"Row {i}: {cols}")
