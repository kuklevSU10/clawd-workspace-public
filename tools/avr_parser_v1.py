"""
AVR Parser v1 - parses Excel AVR files and returns list of entries.
Format matches calc_db.json.

Supports two column layouts:
- Layout A (249, 248, 251, 209-1.1-1.6): name at index 12, unit at 15, price_work at 19, price_mat at 26
- Layout B (209-1.7-1.10): name at index 13, unit at 16, price_work at 20, price_mat at 27 (extra blank col at 12)

Supports two separator row types:
- Format A: "Разделитель"
- Format B (209): "Заказчик" with non-empty work_type
"""
import openpyxl
import json
import os
import sys

# Fixed column indices (0-based) - same in all formats
IDX_MAT_TYPE   = 4   # Col E
IDX_ROW_TYPE   = 5   # Col F


def safe_str(v, default=''):
    if v is None:
        return default
    return str(v).strip()


def safe_float(v, default=0.0):
    if v is None:
        return default
    try:
        return float(v)
    except (ValueError, TypeError):
        return default


def find_data_sheet(wb):
    """Find the data sheet - 'Расчет СМР', 'Расчет' or similar."""
    for name in wb.sheetnames:
        nl = name.lower()
        if "расчет смр" in nl:
            return name

    for name in wb.sheetnames:
        nl = name.lower()
        if "расч" in nl and "смр" in nl:
            return name

    candidates = []
    for name in wb.sheetnames:
        nl = name.lower()
        if "расчет" in nl and "копия" not in nl:
            candidates.append(name)
    if candidates:
        return candidates[0]

    for name in wb.sheetnames:
        if "расчет" in name.lower():
            return name

    return wb.sheetnames[0]


def detect_column_layout(ws):
    """
    Auto-detect column layout by reading row 7 (header).
    Returns dict with column indices for key fields.
    Layout A: name=12, unit=15, coeff=17, price_work=19, price_rub=20, price_mat=26, work_type=6, work_det=7, qty=10
    Layout B: name=13, unit=16, coeff=18, price_work=20, price_rub=21, price_mat=27, work_type=7, work_det=8, qty=11
    """
    header_row = None
    for i, row in enumerate(ws.iter_rows(min_row=7, max_row=7, values_only=True)):
        header_row = list(row)
        break

    if header_row is None:
        # Default layout A
        return _layout_a()

    while len(header_row) < 30:
        header_row.append(None)

    # Look for "Наименование работ" header text
    # In layout A, it's at index 12; in layout B, at index 13
    name_idx = 12  # default
    for idx in range(10, 20):
        val = safe_str(header_row[idx]).lower()
        if "наименование" in val and ("работ" in val or "мат" in val):
            name_idx = idx
            break

    if name_idx <= 12:
        return _layout_a()
    else:
        return _layout_b()


def _layout_a():
    return {
        "work_type": 6,
        "work_det":  7,
        "qty":       10,
        "name":      12,
        "unit":      15,
        "coeff":     17,
        "price_work": 19,
        "price_rub":  20,
        "price_mat":  26,
    }


def _layout_b():
    return {
        "work_type": 7,
        "work_det":  8,
        "qty":       11,
        "name":      13,
        "unit":      16,
        "coeff":     18,
        "price_work": 20,
        "price_rub":  21,
        "price_mat":  27,
    }


def is_separator_row(row_type_lower, work_type_str, name_str):
    """Check if this row is a parent/separator row."""
    if row_type_lower == "разделитель":
        return True
    # "Заказчик" with non-empty work_type (format B, file 209)
    if row_type_lower == "заказчик" and work_type_str and name_str:
        return True
    return False


ROW_TYPES_WORK = {"раб", "суб-раб"}
ROW_TYPES_MAT = {"мат", "суб-мат"}
ROW_TYPES_DATA = ROW_TYPES_WORK | ROW_TYPES_MAT


def parse_file(xlsx_path, log_fn=None):
    """Parse one Excel file. Returns list of entries."""
    if log_fn is None:
        def log_fn(msg):
            print(msg)

    filename = os.path.basename(xlsx_path)
    log_fn(f"\n[PARSE] {filename}")

    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    sheet_name = find_data_sheet(wb)
    log_fn(f"  Sheet: '{sheet_name}'")
    ws = wb[sheet_name]

    # Auto-detect column layout
    cols = detect_column_layout(ws)
    log_fn(f"  Layout: name@{cols['name']}, unit@{cols['unit']}, price_work@{cols['price_work']}, price_mat@{cols['price_mat']}")

    entries = []
    current_entry = None
    min_row_len = max(cols.values()) + 1

    for row_idx, row in enumerate(ws.iter_rows(min_row=11, values_only=True), start=11):
        row = list(row)
        while len(row) < min_row_len:
            row.append(None)

        row_type_raw = safe_str(row[IDX_ROW_TYPE]).strip()
        row_type = row_type_raw.lower()
        name = safe_str(row[cols["name"]])
        work_type = safe_str(row[cols["work_type"]])

        if not row_type:
            continue

        if is_separator_row(row_type, work_type, name):
            if current_entry is not None:
                entries.append(current_entry)

            if not name:
                current_entry = None
                continue

            unit = safe_str(row[cols["unit"]])
            work_detail = safe_str(row[cols["work_det"]])
            qty = safe_float(row[cols["qty"]], 0)

            current_entry = {
                "source": filename,
                "source_row": row_idx,
                "name": name,
                "unit": unit,
                "work_type": work_type,
                "work_detail": work_detail,
                "qty": qty,
                "sub_rows": []
            }

        elif row_type in ROW_TYPES_DATA:
            if current_entry is None:
                continue
            if not name:
                continue

            mat_type_raw = safe_str(row[IDX_MAT_TYPE]).lower()
            if mat_type_raw in {"основ", "основной"}:
                mat_type = "основ"
            elif mat_type_raw in {"вспом", "вспомогательный"}:
                mat_type = "вспом"
            else:
                mat_type = ""

            unit = safe_str(row[cols["unit"]])
            coeff = safe_float(row[cols["coeff"]], 1.0)

            if mat_type == "":
                price = safe_float(row[cols["price_work"]])
                if price == 0.0:
                    price = safe_float(row[cols["price_rub"]])
            else:
                price = safe_float(row[cols["price_mat"]])
                if price == 0.0:
                    price = safe_float(row[cols["price_rub"]])

            if not unit and current_entry["unit"]:
                unit = current_entry["unit"]

            sub_row = {
                "mat_type": mat_type,
                "row_type": row_type_raw,
                "name": name,
                "unit": unit,
                "price": price,
                "coeff": coeff
            }
            current_entry["sub_rows"].append(sub_row)

    if current_entry is not None:
        entries.append(current_entry)

    wb.close()
    log_fn(f"  Found {len(entries)} entries")
    return entries


if __name__ == "__main__":
    import io
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        elif hasattr(sys.stdout, 'buffer'):
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    except Exception:
        pass

    if len(sys.argv) < 2:
        print("Usage: avr_parser_v1.py <xlsx_path> [output_json]")
        sys.exit(1)

    xlsx_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None

    entries = parse_file(xlsx_path)

    print(f"\n=== RESULT: {len(entries)} entries ===")
    if entries:
        print("\nFirst 3 entries:")
        for e in entries[:3]:
            print(f"  - {e['name'][:60]} | unit={e['unit']} | sub_rows={len(e['sub_rows'])}")

    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)
        print(f"\nSaved to: {output_path}")
