import sys, json
sys.path.insert(0, r"C:\Users\kuklev.d.s\clawd")

from skills.notebooklm.scripts.gworkspace_auth import get_sheets_service

SHEET_ID = "12KPn73IuE0SE6S_jHvH6InTDbILfkn0EhjVpLrUHg-U"
OUT = r"C:\Users\kuklev.d.s\clawd\tools\sheets_check.txt"

svc = get_sheets_service()

# Check all 3 sheets - first 5 rows headers
sheets_info = [
    ("Позиции заказчика", "A1:Z5"),
    ("ВОР тренировочный", "A1:Z5"),
    ("ориентировочные вопросы", "A1:Z5"),
]

with open(OUT, "w", encoding="utf-8") as f:
    for sheet_name, rng in sheets_info:
        result = svc.spreadsheets().values().get(
            spreadsheetId=SHEET_ID,
            range=f"'{sheet_name}'!{rng}"
        ).execute()
        rows = result.get("values", [])
        f.write(f"\n=== {sheet_name} — first 5 rows ===\n")
        for i, row in enumerate(rows):
            f.write(f"  Row {i+1}: {row}\n")

print("Done -> sheets_check.txt", flush=True)
