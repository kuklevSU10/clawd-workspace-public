# -*- coding: utf-8 -*-
"""
VOR Excel Parser — reads Excel sheet and outputs JSON section files incrementally.
"""
import openpyxl
import json
import os
import re
import sys

XLSX_PATH = r"C:\Users\kuklev.d.s\Downloads\тест\2025-12-16 _Разбивка стоимости работ (корр.5) _этап 1 (ПОС, коробка, кладка).xlsx"
SHEET_NAME = "ВОР (корр.5) Этап 1"
OUT_DIR = r"C:\Users\kuklev.d.s\clawd\projects\bim-vor\vor_sections"

os.makedirs(OUT_DIR, exist_ok=True)

# ── BIM relevance logic ───────────────────────────────────────────────────────
SKIP_UNITS = {"тн", "кг", "компл", "компл.", "маш/час", "маш.час", "мес", "маш-час"}
SKIP_WORDS = [
    "армирован", "гидроизоляц", "праймер", "мастик", "мембран",
    "шнур", "шпонк", "вилатерм", "пеноплэкс", "анкер", "дюбель",
    "прокат", "уголок", "швеллер", "арматур",
]
# "трубы" — skip only if NOT "забетонировать"
HIGH_UNITS = {"м3", "м2"}
HIGH_WORDS = ["бетонирование", "кладка", "монолитн", "перекрыти", "колонн", "стен", "фундамент", "лестнич"]

def bim_relevance(name: str, unit: str) -> str:
    n_low = name.lower() if name else ""
    u = (unit or "").strip().lower()

    # SKIP by unit
    if u in SKIP_UNITS:
        return "SKIP"
    # SKIP by word (трубы special case)
    for w in SKIP_WORDS:
        if w in n_low:
            return "SKIP"
    # "трубы" → skip unless "забетонировать" present
    if "труб" in n_low and "забетонировать" not in n_low:
        return "SKIP"
    # HIGH
    if u in HIGH_UNITS:
        for hw in HIGH_WORDS:
            if hw in n_low:
                return "HIGH"
        return "MEDIUM"
    # LOW
    if u == "шт":
        return "LOW"
    return "MEDIUM"

# ── Load sheet ────────────────────────────────────────────────────────────────
wb = openpyxl.load_workbook(XLSX_PATH, read_only=True, data_only=True)
ws = wb[SHEET_NAME]

all_rows = []
for row in ws.iter_rows(min_row=1, max_row=ws.max_row, values_only=True):
    all_rows.append(row)
wb.close()

print("[INFO] Loaded {} rows".format(len(all_rows)), flush=True)

# ── Dump raw rows to file for inspection ─────────────────────────────────────
raw_path = os.path.join(OUT_DIR, "raw_preview.txt")
with open(raw_path, "w", encoding="utf-8") as f:
    for i, row in enumerate(all_rows, 1):
        cols = []
        for c in row[:7]:
            if c is None:
                cols.append("")
            else:
                s = str(c).replace("\n", " ").strip()[:60]
                cols.append(s)
        f.write("Row {:3d}: {}\n".format(i, cols))
print("[INFO] Raw preview written to", raw_path, flush=True)

# ── Parse sections ────────────────────────────────────────────────────────────
def cell_str(v) -> str:
    if v is None:
        return ""
    return str(v).strip()

def cell_num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return v
    try:
        return float(str(v).strip().replace(",", "."))
    except Exception:
        return None

sections = []          # list of section dicts
current_section = None
current_subsection = ""
section_counter = 0

def new_section(name, row_start):
    global section_counter
    section_counter += 1
    sid = "{:02d}".format(section_counter)
    return {
        "section_id": sid,
        "section_name": name,
        "row_start": row_start,
        "row_end": row_start,
        "positions": [],
    }

def save_section(sec):
    """Write section JSON file immediately."""
    filename = "section_{}.json".format(sec["section_id"])
    path = os.path.join(OUT_DIR, filename)
    data = {
        "section_id": sec["section_id"],
        "section_name": sec["section_name"],
        "positions": sec["positions"],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("[SAVED] {} — {} positions".format(filename, len(sec["positions"])), flush=True)
    return filename

# Data starts at row 5 (index 4 in 0-based)
DATA_START = 4  # 0-based index = row 5

for row_idx in range(DATA_START, len(all_rows)):
    row = all_rows[row_idx]
    row_num = row_idx + 1  # 1-based

    col2 = cell_str(row[1] if len(row) > 1 else None)  # Наименование
    col3 = cell_str(row[2] if len(row) > 2 else None)  # Ед. изм.
    col4_raw = row[3] if len(row) > 3 else None        # Кол-во заказчик
    col4_str = cell_str(col4_raw)
    qty_client = cell_num(col4_raw)

    # Determine column 5 index (qty_gp_col = column index 5 = col E = index 4 in 0-based)
    qty_gp_col_idx = 4  # col5 = index 4 (0-based)

    if not col2:
        # Empty row — skip
        if current_section:
            current_section["row_end"] = row_num
        continue

    has_unit = bool(col3)
    has_qty = col4_str != "" and qty_client is not None

    if not has_unit:
        # ЗАГОЛОВОК — new section or subsection
        if current_section is None:
            # First section
            current_section = new_section(col2, row_num)
            current_subsection = ""
        elif len(current_section["positions"]) == 0:
            # Section is empty — just rename it
            current_section["section_name"] = col2
            current_section["row_start"] = row_num
            current_subsection = ""
        else:
            # Close current section, start new
            current_section["row_end"] = row_num - 1
            sections.append(current_section)
            save_section(current_section)
            current_section = new_section(col2, row_num)
            current_subsection = ""
    elif has_unit and not has_qty:
        # ПОДЗАГОЛОВОК — update subsection name only
        current_subsection = col2
    elif has_unit and has_qty:
        # ПОЗИЦИЯ — add to current section
        if current_section is None:
            current_section = new_section("Без раздела", row_num)
            current_subsection = ""
        relevance = bim_relevance(col2, col3)
        position = {
            "row_index": row_num,
            "name": col2,
            "unit": col3,
            "qty_client": qty_client,
            "qty_gp_col": qty_gp_col_idx,
            "subsection": current_subsection,
            "bim_relevance": relevance,
            "status": "pending",
        }
        current_section["positions"].append(position)
        current_section["row_end"] = row_num

# Close last section
if current_section and len(current_section["positions"]) > 0:
    sections.append(current_section)
    save_section(current_section)
elif current_section:
    # empty trailing section — discard
    pass

# ── Build section_index.json ──────────────────────────────────────────────────
index = []
total_positions = 0
counts = {"SKIP": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}

for sec in sections:
    bim_high = sum(1 for p in sec["positions"] if p["bim_relevance"] == "HIGH")
    filename = "section_{}.json".format(sec["section_id"])
    index.append({
        "section_id": sec["section_id"],
        "name": sec["section_name"],
        "file": filename,
        "row_start": sec["row_start"],
        "row_end": sec["row_end"],
        "positions_count": len(sec["positions"]),
        "bim_high": bim_high,
    })
    total_positions += len(sec["positions"])
    for p in sec["positions"]:
        r = p["bim_relevance"]
        counts[r] = counts.get(r, 0) + 1

index_path = os.path.join(OUT_DIR, "section_index.json")
with open(index_path, "w", encoding="utf-8") as f:
    json.dump(index, f, ensure_ascii=False, indent=2)

print("[INFO] section_index.json written", flush=True)
print("[SUMMARY] Sections: {}".format(len(sections)), flush=True)
print("[SUMMARY] Total positions: {}".format(total_positions), flush=True)
print("[SUMMARY] SKIP={} HIGH={} MEDIUM={} LOW={}".format(
    counts.get("SKIP",0), counts.get("HIGH",0), counts.get("MEDIUM",0), counts.get("LOW",0)), flush=True)
