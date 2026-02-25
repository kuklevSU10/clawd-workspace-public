import json
from pathlib import Path

CALC_DB = r"C:\Users\kuklev.d.s\clawd\tools\calc_db.json"
RESULTS = r"C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\04_pricing_results.json"
OUT     = r"C:\Users\kuklev.d.s\clawd\tools\subrows_result.txt"

results = json.loads(Path(RESULTS).read_text(encoding="utf-8"))
calc_db = json.loads(Path(CALC_DB).read_text(encoding="utf-8"))

# Build index by name
db_index = {e["name"]: e for e in calc_db}

with open(OUT, "w", encoding="utf-8") as f:
    for pos in results:
        num   = pos["num"]
        vol   = pos["volume"]
        match = pos["avr_match"]
        entry = db_index.get(match)

        f.write(f"\n{'='*100}\n")
        f.write(f"ПОЗИЦИЯ {num} | vol={vol} {pos['unit']} | final_price={pos['final_price_m2']} р/м2\n")
        f.write(f"AVR матч: {match}\n")
        f.write(f"Источник: {pos['avr_source']}\n")

        if not entry:
            f.write("  [!] МАТЧ НЕ НАЙДЕН В БАЗЕ\n")
            continue

        sub_rows = entry.get("sub_rows", [])
        f.write(f"sub_rows ({len(sub_rows)} строк):\n")

        work_total = 0.0
        mat_total  = 0.0

        for sr in sub_rows:
            mt    = sr.get("mat_type", "")
            price = float(sr.get("price", 0.0) or 0.0)
            coeff = float(sr.get("coeff", 1.0) or 1.0)
            unit  = sr.get("unit", "") or ""
            name  = sr.get("name", "") or ""
            tag   = {"": "РАБОТА", "основ": "МАТ_ОСН", "вспом": "МАТ_ВСОМ"}.get(mt, mt)

            # Compute effective price per m2
            thick_m = pos.get("thickness_mm", 0) / 1000.0
            if any(u in unit.lower() for u in ["м3", "куб", "m3"]) and thick_m > 0:
                eff_price = price * thick_m
                note = f"×{thick_m}м (конвертация м3→м2)"
            else:
                eff_price = price * coeff
                note = f"×coeff={coeff}"

            line_total = eff_price * vol

            f.write(f"  [{tag}] {name[:60]:60s} | {unit:4s} | цена={price:10.2f} | эфф={eff_price:8.2f}/м2 | итого={line_total:12.2f}\n")

            if mt == "":
                work_total += line_total
            elif mt in ("основ", "вспом"):
                mat_total += line_total

        f.write(f"  ── РАБОТЫ итого: {work_total:,.2f} | МАТЕРИАЛЫ итого: {mat_total:,.2f} | ВСЕГО: {work_total+mat_total:,.2f}\n")
        f.write(f"  ── Наша итоговая цена: {pos['final_price_m2'] * vol:,.2f} (по market matrix)\n")

print("Done -> subrows_result.txt", flush=True)
