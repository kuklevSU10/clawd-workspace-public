import json
with open(r"C:\Users\kuklev.d.s\clawd\tools\vor_positions.json", "r", encoding="utf-8") as f:
    data = json.load(f)
for p in data:
    row = p["row"]
    if 16 <= row <= 28:
        num = p["num"]
        name = p["name"][:60]
        unit = p["unit"]
        level = p["level"]
        print(f"Row {row}: num={repr(num)}, level={repr(level)}, unit={repr(unit)}, name={repr(name)}")
