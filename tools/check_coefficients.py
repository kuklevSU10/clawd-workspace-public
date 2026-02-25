import json

OUT_PATH = r"C:\Users\kuklev.d.s\clawd\tools\coeff_check.txt"

with open(r"C:\Users\kuklev.d.s\clawd\tools\calc_db.json", encoding="utf-8") as f:
    data = json.load(f)

out = []

def p(s=""):
    out.append(str(s))

targets = [
    ("ГСБ 200мм", ["газобетон", "200"]),
    ("ГСБ 100мм", ["газобетон", "100"]),
    ("Ytong 200", ["ytong", "200"]),
]

for label, kws in targets:
    results = [r for r in data if all(k.lower() in r.get("name","").lower() for k in kws)]
    p()
    p("=" * 65)
    p(f"ПОИСК: {label}  ({len(results)} записей в базе)")
    p("=" * 65)

    for rec in results[:2]:
        top_unit = rec.get("unit", "?")
        p(f"\n  Позиция: {rec.get('name','')[:75]}")
        p(f"  Ед.изм верхнего уровня: [{top_unit}]  |  source_row: {rec.get('source_row')}")
        p(f"  Тип: {rec.get('work_type')} | {rec.get('work_detail')}")
        p(f"  Состав ({len(rec.get('sub_rows',[]))} строк):")

        total = 0
        for sub in rec.get("sub_rows", []):
            mt = sub.get("mat_type", "")
            price = float(sub.get("price") or 0)
            raw_coeff = sub.get("coeff")
            coeff = float(raw_coeff) if isinstance(raw_coeff, (int, float)) else 1.0
            unit = str(sub.get("unit") or "")
            name = str(sub.get("name") or "")[:55]
            mt_label = {"": "РАБОТА  ", "основ": "МАТ.ОСН ", "вспом": "МАТ.ВСПОМ"}.get(mt, mt)
            cost = price * coeff
            total += cost
            p(f"    [{mt_label}]  {price:>10.2f} р/{unit:<5}  x{coeff:<8.4f}  = {cost:>10.2f} р  |  {name}")

        p(f"\n  >>> ИТОГО на 1 {top_unit}: {total:.2f} р")
        if top_unit in ("куб.м", "м3", "м куб"):
            p(f"  >>> Перевод в р/м2 для 200мм стены: {total * 0.20:.2f} р/м2")
            p(f"  >>> Перевод в р/м2 для 100мм стены: {total * 0.10:.2f} р/м2")
        p()

with open(OUT_PATH, "w", encoding="utf-8") as f:
    f.write("\n".join(out))

import builtins
builtins.print(f"OK -> {OUT_PATH}")
