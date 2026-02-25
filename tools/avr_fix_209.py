"""
Re-process 209 files with updated parser (Заказчик as separator).
Adds new unique entries to calc_db.json.
"""
import json
import os
import sys
import traceback

TOOLS_DIR = r"C:\Users\kuklev.d.s\clawd\tools"
OUT_LOG = os.path.join(TOOLS_DIR, "fix209_out.txt")
log_f = open(OUT_LOG, 'w', encoding='utf-8')

def log(msg=""):
    log_f.write(msg + "\n")
    log_f.flush()

log("=== AVR FIX 209 FILES ===")

sys.path.insert(0, TOOLS_DIR)
from avr_parser_v1 import parse_file

CALC_DB_PATH = os.path.join(TOOLS_DIR, "calc_db.json")

FILES_209 = [
    (4, r"C:\Users\kuklev.d.s\Downloads\209. ЖК Адмирала Макарова Секция 1.7-1.10.xlsx"),
    (5, r"C:\Users\kuklev.d.s\Downloads\209. ЖК Адмирала Макарова Секция 1.1-1.6 (1).xlsx"),
]

# Load current DB
log("Loading current calc_db.json...")
with open(CALC_DB_PATH, encoding='utf-8') as f:
    calc_db = json.load(f)

start_count = len(calc_db)
log(f"  Current entries: {start_count}")

existing_names = set(e['name'].lower().strip() for e in calc_db)
log(f"  Unique names: {len(existing_names)}")

total_found = 0
total_new = 0
total_skip = 0

for file_num, xlsx_path in FILES_209:
    filename = os.path.basename(xlsx_path)
    log(f"\n{'='*60}")
    log(f"File {file_num}/5: {filename}")

    if not os.path.exists(xlsx_path):
        log(f"  ERROR: File not found!")
        continue

    try:
        entries = parse_file(xlsx_path, log_fn=log)
    except Exception as ex:
        log(f"  ERROR: {ex}")
        log(traceback.format_exc())
        continue

    file_found = len(entries)
    file_new = 0
    file_skip = 0
    file_new_entries = []

    for entry in entries:
        name_key = entry['name'].lower().strip()
        if name_key in existing_names:
            log(f"  SKIP: {entry['name'][:70]}")
            file_skip += 1
        else:
            existing_names.add(name_key)
            file_new_entries.append(entry)
            calc_db.append(entry)
            file_new += 1

    total_found += file_found
    total_new += file_new
    total_skip += file_skip

    # Save intermediate
    out_path = os.path.join(TOOLS_DIR, f"new_entries_{file_num}.json")
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(file_new_entries, f, ensure_ascii=False, indent=2)

    log(f"  SUMMARY: found={file_found}, new={file_new}, skip={file_skip}")

# Save updated DB
with open(CALC_DB_PATH, 'w', encoding='utf-8') as f:
    json.dump(calc_db, f, ensure_ascii=False, indent=2)

new_total = len(calc_db)
new_size = os.path.getsize(CALC_DB_PATH)

log(f"\n{'='*60}")
log(f"FIX 209 RESULT:")
log(f"  Before: {start_count} entries")
log(f"  Found in files 4,5: {total_found}")
log(f"  New added: {total_new}")
log(f"  Duplicates skipped: {total_skip}")
log(f"  After: {new_total} entries")
log(f"  Size: {new_size:,} bytes")
log("FIX DONE")
log_f.close()
