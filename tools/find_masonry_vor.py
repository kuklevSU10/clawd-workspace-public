import json

with open(r"C:\Users\kuklev.d.s\clawd\tools\vor_positions.json", encoding="utf-8") as f:
    vor = json.load(f)

keywords = ["кладка", "кладки", "кирпич", "блок", "перегородк", "газобетон", "газосиликат", "керамзит", "пеноблок"]
hits = [p for p in vor if not p.get("is_header") and any(k in p["name"].lower() for k in keywords)]

print(f"Кладочных позиций в ВОРе: {len(hits)}")
for p in hits[:25]:
    print(f"  {p['num']:12s} | {p['unit']:8s} | {p['name'][:60]}")
