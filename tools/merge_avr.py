import json, os, glob

BASE = r"C:\Users\kuklev.d.s\clawd\tools"

# Загрузить оригинал
with open(os.path.join(BASE, "calc_db.json"), encoding="utf-8") as f:
    original = json.load(f)

orig_names = {r.get("name","").lower().strip() for r in original}
print(f"Оригинал: {len(original)} записей", flush=True)

# Загрузить все new_entries (кроме test)
new_files = sorted(f for f in glob.glob(os.path.join(BASE, "new_entries_*.json"))
                   if "test" not in f)
print(f"Файлов для слияния: {len(new_files)}", flush=True)

all_new = []
skipped = 0

for path in new_files:
    fname = os.path.basename(path)
    with open(path, encoding="utf-8") as f:
        entries = json.load(f)

    added = 0
    dup = 0
    for rec in entries:
        name = rec.get("name","").lower().strip()
        if name in orig_names:
            dup += 1
            skipped += 1
        else:
            all_new.append(rec)
            orig_names.add(name)
            added += 1

    print(f"  {fname}: {len(entries)} zapisej | new={added} dup={dup}", flush=True)

print(f"\nВсего новых: {len(all_new)}, дублей пропущено: {skipped}", flush=True)

# Объединить
merged = original + all_new
print(f"Итого в базе: {len(merged)} записей", flush=True)

# Сохранить
out_path = os.path.join(BASE, "calc_db.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(merged, f, ensure_ascii=False, indent=2)

size_mb = os.path.getsize(out_path) / 1024 / 1024
print(f"Сохранено: {out_path} ({size_mb:.1f} МБ)", flush=True)
