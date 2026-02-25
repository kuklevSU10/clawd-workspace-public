import json

with open(r"C:\Users\kuklev.d.s\clawd\tools\calc_db.json", encoding="utf-8") as f:
    data = json.load(f)

keywords = ["газобетон", "кирпич", "перегородки", "кладка", "блок"]
samples = []
for rec in data:
    name = rec.get("name", "").lower()
    if any(k in name for k in keywords):
        samples.append(rec)

seen = set()
filtered = []
for s in samples:
    key = s.get("work_type", "") + "|" + s.get("unit", "")
    if key not in seen and len(filtered) < 8:
        seen.add(key)
        filtered.append(s)

lines = []
lines.append("=" * 70)
lines.append("ПРИМЕРЫ ЗАПИСЕЙ ИЗ БАЗЫ АВР РАСЦЕНОК")
lines.append("=" * 70)

for i, rec in enumerate(filtered, 1):
    lines.append(f"\n[{i}] {rec.get('name', '')}")
    lines.append(f"    Ед.изм: {rec.get('unit', '-')}  |  Источник: {rec.get('source', '-')}  |  Строка: {rec.get('source_row', '-')}")
    lines.append(f"    Тип работы: {rec.get('work_type', '-')}")
    if rec.get("work_detail"):
        lines.append(f"    Детали: {rec.get('work_detail', '')}")

    sub_rows = rec.get("sub_rows", [])
    if sub_rows:
        lines.append(f"    --- Состав ({len(sub_rows)} строк) ---")
        for sub in sub_rows:
            mt = sub.get("mat_type", "")
            mt_label = {"": "[РАБОТА]   ", "основ": "[МАТ.ОСНОВН]", "вспом": "[МАТ.ВСПОМ ]"}.get(mt, f"[{mt}]")
            price = sub.get("price") or 0
            coeff = sub.get("coeff") or ""
            unit = sub.get("unit") or ""
            name = sub.get("name") or ""
            coeff_str = f"  x{coeff}" if coeff else ""
            lines.append(f"    {mt_label}  {price:>10.2f} р/{unit:<6}{coeff_str}  -- {name[:60]}")
    lines.append("")

out_path = r"C:\Users\kuklev.d.s\clawd\tools\avr_samples.txt"
with open(out_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print(f"OK: {out_path}", flush=True)
