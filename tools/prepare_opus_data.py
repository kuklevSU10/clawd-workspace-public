"""Готовит полный датасет для Opus: 12 позиций + sub_rows из AVR."""
import json
from pathlib import Path

CALC_DB  = r"C:\Users\kuklev.d.s\clawd\tools\calc_db.json"
RESULTS  = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\04_pricing_results.json"
CORRECT  = r"C:\Users\kuklev.d.s\clawd\tools\correct_rows.json"
OUT      = r"C:\Users\kuklev.d.s\clawd\tools\opus_input_data.json"

results  = json.loads(Path(RESULTS).read_text(encoding="utf-8"))
calc_db  = json.loads(Path(CALC_DB).read_text(encoding="utf-8"))
correct  = json.loads(Path(CORRECT).read_text(encoding="utf-8"))

db_index = {e["name"]: e for e in calc_db}
corr_idx = {c["num"]: c for c in correct}

output = []
for pos in results:
    num   = pos["num"]
    match = pos["avr_match"]
    entry = db_index.get(match, {})
    corr  = corr_idx.get(num, {})

    sub_rows = entry.get("sub_rows", [])
    # Убираем строки с price=0 (нулевые работы)
    sub_rows_clean = []
    for sr in sub_rows:
        try:
            p = float(sr.get("price") or 0)
        except:
            p = 0.0
        if p > 0:
            sr2 = dict(sr)
            sr2["price"] = p
            sr2["coeff"] = float(sr.get("coeff") or 1.0)
            sub_rows_clean.append(sr2)

    output.append({
        "num":          num,
        "name":         pos.get("name", ""),
        "volume":       pos.get("volume", 0),
        "unit":         pos.get("unit", "м2"),
        "thickness_mm": pos.get("thickness_mm", 0),
        "final_price":  pos.get("final_price_m2", 0),
        "sheet_row":    corr.get("row", 0),
        "avr_match":    match,
        "avr_source":   pos.get("avr_source", ""),
        "sub_rows":     sub_rows_clean
    })

Path(OUT).write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Saved {len(output)} positions to opus_input_data.json", flush=True)
for o in output:
    print(f"  {o['num']:12s} | vol={o['volume']:8.2f} | sub_rows={len(o['sub_rows'])} | match: {o['avr_match'][:60]}", flush=True)
