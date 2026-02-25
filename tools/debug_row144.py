"""Debug crash at row 144"""
import json, sys

with open(r"C:\Users\kuklev.d.s\clawd\tools\matching_results.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# Find the position with vor_row around 142-150
for item in data:
    row = item.get("vor_row", 0)
    if 141 <= row <= 160:
        num = item["vor_num"]
        name = item["vor_name"][:60]
        score = item.get("best_score", 0)
        unit = item.get("vor_unit", "")
        matches = item.get("matches", [])
        print(f"row={row}, num={num}, score={score:.2f}, unit={repr(unit)}")
        print(f"  name={repr(name)}")
        if matches:
            sr = matches[0].get("sub_rows", [])
            print(f"  sub_rows={len(sr)}")
            for s in sr[:3]:
                print(f"    {s.get('row_type')} {repr(s.get('name','')[:40])} price={s.get('price')}")
        print()

# Now try to simulate process_position for rows that come after checkpoint (after row 140ish)
# What position comes AFTER row 143 in the "good" list?
good = [x for x in data if x.get("best_score", 0) >= 0.85 and x.get("vor_unit", "")]
print(f"\nTotal good: {len(good)}")
for i, item in enumerate(good):
    if 99 <= i <= 115:  # positions around the 100th in the good list
        row = item["vor_row"]
        num = item["vor_num"]
        score = item.get("best_score", 0)
        print(f"  good[{i}]: row={row}, num={num}, score={score:.2f}")
