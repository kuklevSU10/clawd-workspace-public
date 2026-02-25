"""
AVR Pipeline - runs parser on all 5 files, deduplicates, saves.
Writes all output to pipeline_out.txt to avoid encoding issues.
"""
import json
import os
import sys
import traceback

TOOLS_DIR = r"C:\Users\kuklev.d.s\clawd\tools"
OUT_LOG = os.path.join(TOOLS_DIR, "pipeline_out.txt")

# Open log file
log_f = open(OUT_LOG, 'w', encoding='utf-8')

def log(msg=""):
    log_f.write(msg + "\n")
    log_f.flush()

log("=== AVR PIPELINE START ===")

# Add tools dir to path for import
sys.path.insert(0, TOOLS_DIR)
from avr_parser_v1 import parse_file

CALC_DB_PATH = os.path.join(TOOLS_DIR, "calc_db.json")

FILES = [
    r"C:\Users\kuklev.d.s\Downloads\249. ЖК Дом Горизонтов (TOUCH).xlsx",
    r"C:\Users\kuklev.d.s\Downloads\248. ЖК Новые смыслы (UniKey).xlsx",
    r"C:\Users\kuklev.d.s\Downloads\251. ЖК Лодочная 27 (Атлас Девелопмент).xlsx",
    r"C:\Users\kuklev.d.s\Downloads\209. ЖК Адмирала Макарова Секция 1.7-1.10.xlsx",
    r"C:\Users\kuklev.d.s\Downloads\209. ЖК Адмирала Макарова Секция 1.1-1.6 (1).xlsx",
]

# 1. Load existing DB
log(f"Loading existing calc_db.json...")
with open(CALC_DB_PATH, encoding='utf-8') as f:
    calc_db = json.load(f)

original_count = len(calc_db)
log(f"  Existing entries: {original_count}")

# Create set of existing names for deduplication
existing_names = set(e['name'].lower().strip() for e in calc_db)
log(f"  Unique names in base: {len(existing_names)}")

# 2. Process each file
total_found = 0
total_new = 0
total_skip = 0
all_new_entries = []
file_logs = []

for file_num, xlsx_path in enumerate(FILES, start=1):
    filename = os.path.basename(xlsx_path)
    log(f"\n{'='*60}")
    log(f"File {file_num}/5: {filename}")

    if not os.path.exists(xlsx_path):
        msg = f"  ERROR: File not found: {xlsx_path}"
        log(msg)
        file_logs.append(f"\n### Файл {file_num}: {filename}\n- ОШИБКА: файл не найден\n")
        continue

    try:
        entries = parse_file(xlsx_path, log_fn=log)
    except Exception as ex:
        log(f"  ERROR parsing {filename}: {ex}")
        log(traceback.format_exc())
        file_logs.append(f"\n### Файл {file_num}: {filename}\n- ОШИБКА: {ex}\n")
        continue

    file_found = len(entries)
    file_new = 0
    file_skip = 0
    file_new_entries = []

    for entry in entries:
        name_key = entry['name'].lower().strip()
        if name_key in existing_names:
            log(f"  SKIP (дубль): {entry['name'][:70]}")
            file_skip += 1
        else:
            existing_names.add(name_key)
            file_new_entries.append(entry)
            file_new += 1

    total_found += file_found
    total_new += file_new
    total_skip += file_skip
    all_new_entries.extend(file_new_entries)

    # Save intermediate result
    out_path = os.path.join(TOOLS_DIR, f"new_entries_{file_num}.json")
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(file_new_entries, f, ensure_ascii=False, indent=2)

    summary = (
        f"\n### Файл {file_num}: {filename}\n"
        f"- Найдено позиций: {file_found}\n"
        f"- Новых (уникальных): {file_new}\n"
        f"- Дублей пропущено: {file_skip}\n"
        f"- Сохранено в: new_entries_{file_num}.json\n"
    )
    file_logs.append(summary)
    log(f"\n  SUMMARY: found={file_found}, new={file_new}, skip={file_skip}")

# 3. Merge and save
log(f"\n{'='*60}")
log(f"Merging {len(all_new_entries)} new entries into calc_db...")

calc_db.extend(all_new_entries)
new_total = len(calc_db)

with open(CALC_DB_PATH, 'w', encoding='utf-8') as f:
    json.dump(calc_db, f, ensure_ascii=False, indent=2)

new_size = os.path.getsize(CALC_DB_PATH)
log(f"  calc_db.json saved: {new_total} entries, {new_size:,} bytes")

# 4. Print final stats
log(f"\n{'='*60}")
log(f"ИТОГ:")
log(f"  Файлов обработано: 5")
log(f"  Позиций в оригинале: {original_count}")
log(f"  Найдено в 5 файлах: {total_found}")
log(f"  Новых добавлено: {total_new}")
log(f"  Дублей пропущено: {total_skip}")
log(f"  Итого в базе: {new_total}")

# Write to pipeline_result.txt for parse_log
result_content = "\n## Шаг 4: Обработка всех 5 файлов\n"
result_content += "\n".join(file_logs)
result_content += f"""
## Шаг 5: Объединение и сохранение

- Позиций в оригинале: {original_count}
- Новых из 5 файлов: {total_new}
- Дублей пропущено: {total_skip}
- Итого в базе: {new_total}
- Размер calc_db.json: {new_size:,} байт
"""

with open(os.path.join(TOOLS_DIR, "pipeline_result.txt"), 'w', encoding='utf-8') as f:
    f.write(result_content)

log("\nResults written to pipeline_result.txt")
log("PIPELINE DONE")
log_f.close()
