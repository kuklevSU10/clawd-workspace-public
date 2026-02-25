import json
from collections import Counter

with open(r"C:\Users\kuklev.d.s\clawd\tools\calc_db.json", encoding="utf-8") as f:
    data = json.load(f)

# Все источники и их количество
sources = Counter(r.get("source", "") for r in data)

out = []
out.append("=== ИСТОЧНИКИ В БАЗЕ АВР ===\n")
for src, cnt in sources.most_common():
    out.append(f"  {cnt:>5} записей  |  {src}")

out.append(f"\n  ИТОГО: {len(data)} записей, {len(sources)} источников")

# По 1 примеру из каждого источника (кроме Расчет 1)
out.append("\n\n=== ПРИМЕРЫ ИЗ КАЖДОГО ИСТОЧНИКА ===")
shown = set()
for rec in data:
    src = rec.get("source", "")
    if src == "Расчет 1" or src in shown:
        continue
    shown.add(src)
    top_unit = rec.get("unit", "?")
    out.append(f"\n--- Источник: [{src}] ---")
    out.append(f"  Позиция: {rec.get('name','')[:80]}")
    out.append(f"  Ед.изм: [{top_unit}]  |  Строка: {rec.get('source_row')}  |  Тип: {rec.get('work_type')}")
    subs = rec.get("sub_rows", [])
    out.append(f"  Состав ({len(subs)} строк):")
    for sub in subs[:6]:
        mt = sub.get("mat_type","")
        mt_lbl = {"":"РАБОТА  ","основ":"МАТ.ОСН ","вспом":"МАТ.ВСПОМ"}.get(mt, mt)
        price = float(sub.get("price") or 0)
        coeff = sub.get("coeff")
        coeff = float(coeff) if isinstance(coeff,(int,float)) else 1.0
        unit = str(sub.get("unit") or "")
        name = str(sub.get("name") or "")[:55]
        out.append(f"    [{mt_lbl}]  {price:>10.2f} р/{unit:<5}  x{coeff:<8.4f}  |  {name}")
    if len(subs) > 6:
        out.append(f"    ... ещё {len(subs)-6} строк")

with open(r"C:\Users\kuklev.d.s\clawd\tools\avr_sources_report.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(out))

import builtins
builtins.print("OK")
