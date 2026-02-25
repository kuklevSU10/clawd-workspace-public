import json
with open(r"C:\Users\kuklev.d.s\clawd\tools\vor_positions.json", encoding="utf-8") as f:
    vor = json.load(f)

keywords = ["монолит", "перекрыти", "железобетон", "ж/б", "опалубк", "армирован", "колонн", "ригел", "пилон", "фундаментн", "стена монол", "плита перекр"]
hits = [p for p in vor if not p.get("is_header") and any(k in p["name"].lower() for k in keywords)]
print(f"Монолитных позиций (точные keywords): {len(hits)}")
for p in hits[:20]:
    print(f"  {p['num']:12s} | {p['unit']:8s} | {p['name'][:65]}")
