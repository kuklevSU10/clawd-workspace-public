# -*- coding: utf-8 -*-
"""
Phase 4 - AVR Pricing for Kladka positions (ZhK Muza demorun)
"""
import json
import os
import sys
from datetime import date

BASE = r"C:\Users\kuklev.d.s\clawd"
VOR_PATH = os.path.join(BASE, r"tenders\muza_demorun\kladka\02_vor_enriched.json")
DB_PATH = os.path.join(BASE, r"tools\calc_db.json")
OUT_JSON = os.path.join(BASE, r"tenders\muza_demorun\kladka\04_pricing_results.json")
OUT_TXT  = os.path.join(BASE, r"tenders\muza_demorun\kladka\04_pricing_report.txt")

MARKET_MATRIX = {
    80:  {"min": 3000, "target": 4000, "max": 6000},
    100: {"min": 3000, "target": 4000, "max": 6000},
    120: {"min": 3000, "target": 4000, "max": 6000},
    150: {"min": 3000, "target": 4000, "max": 6000},
    190: {"min": 3610, "target": 4560, "max": 5700},
    200: {"min": 3800, "target": 4800, "max": 6000},
    250: {"min": 4750, "target": 6000, "max": 7500},
}


def calc_full_price(entry, thickness_mm):
    thickness_m = thickness_mm / 1000.0
    work_price = 0.0
    mat_price = 0.0
    for sub in entry.get("sub_rows", []):
        mat_type = sub.get("mat_type", "")
        price = sub.get("price", 0.0)
        if price is None:
            price = 0.0
        coeff = sub.get("coeff", 1.0)
        if coeff is None or coeff == "":
            coeff = 1.0
        try:
            coeff = float(coeff)
        except (ValueError, TypeError):
            coeff = 1.0
        unit = sub.get("unit", "").lower()
        if mat_type == "":
            if any(u in unit for u in ["\u043c3", "\u043a\u0443\u0431", "m3"]):
                work_price += price * thickness_m
            else:
                work_price += price
        elif mat_type in ("основ", "вспом"):
            mat_price += price * coeff
    return work_price + mat_price


def market_correct(avr_price, thickness_mm):
    m = MARKET_MATRIX.get(thickness_mm, {"min": 3000, "target": 4500, "max": 7000})
    market_min_price = m["min"] * 1.10
    final = max(avr_price, market_min_price)
    cap = m["max"] * 1.05
    return min(final, cap)


def find_match(db, material_type, thickness_mm):
    """Find best AVR match. Returns (entry, score) or (None, 0)."""
    mat_lower = (material_type or "").lower()
    
    # Build keyword sets per material type
    if "кирпич" in mat_lower:
        kw_required = ["кирпич"]
        kw_optional = []
    elif mat_lower in ("гсб_d500", "гсб_d600", "гсб"):
        kw_required = []
        kw_optional = ["газобетон", "ячеист", "ytong"]
    elif "ксц" in mat_lower or "кср" in mat_lower:
        kw_required = []
        kw_optional = ["бетонный камень", "силикатный", "ксц", "кср"]
    elif "блок_полнотелый" in mat_lower or "блок" in mat_lower:
        kw_required = []
        kw_optional = ["перегородки 80", "пазогребн", "блок 80", "полнотелый", "газобетон", "ячеист"]
    else:
        kw_required = []
        kw_optional = ["газобетон", "ячеист", "бетонный камень", "кирпич"]
    
    candidates = []
    for entry in db:
        name = entry.get("name", "").lower()
        # Must match at least one keyword
        if kw_required and not any(k in name for k in kw_required):
            continue
        if not kw_required and kw_optional:
            if not any(k in name for k in kw_optional):
                continue
        # Score based on thickness match
        score = 0
        # Look for thickness in name
        t_str = str(thickness_mm)
        if t_str in name:
            score += 10
        # Check unit
        unit = entry.get("unit", "").lower()
        if "м2" in unit or "кв.м" in unit or "кв м" in unit:
            score += 5
        candidates.append((entry, score))
    
    if not candidates:
        return None, 0
    
    # Sort by score desc
    candidates.sort(key=lambda x: x[1], reverse=True)
    # Return best
    return candidates[0]


def main():
    print('[LOAD] Reading VOR...', flush=True)
    with open(r'C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\02_vor_enriched.json', encoding='utf-8') as f:
        vor_data = json.load(f)
    positions = vor_data['positions']
    print('[LOAD] ' + str(len(positions)) + ' positions loaded', flush=True)

    print('[LOAD] Reading calc_db...', flush=True)
    with open(r'C:\Users\kuklev.d.s\clawd\tools\calc_db.json', encoding='utf-8') as f:
        db = json.load(f)
    print('[LOAD] ' + str(len(db)) + ' AVR entries loaded', flush=True)

    results = []
    for pos in positions:
        num = pos.get('num', '')
        name = pos.get('name', '')
        mat_type = pos.get('material_type', '')
        thickness = pos.get('thickness_mm', 0)
        volume = pos.get('volume', 0.0)
        unit = pos.get('unit', 'm2')
        zone = pos.get('zone', '')
        wall_type = pos.get('wall_type', '')
        nb_notes = pos.get('nb_notes', '')

        print('[PRICE] ' + num + ' | ' + mat_type + ' ' + str(thickness) + 'mm', flush=True)

        entry, score = find_match(db, mat_type, thickness)

        if entry is None or score == 0:
            m = MARKET_MATRIX.get(thickness, {'min': 3000, 'target': 4500, 'max': 7000})
            final_price = m['min'] * 1.15
            status = 'RED'
            avr_match = 'NOT FOUND'
            avr_source = ''
            avr_raw = 0.0
        else:
            t_mm = thickness if thickness > 0 else 200
            raw_price = calc_full_price(entry, t_mm)
            final_price = market_correct(raw_price, t_mm)
            m = MARKET_MATRIX.get(t_mm, {'min': 3000, 'max': 7000})
            market_min = m['min'] * 1.10
            if raw_price < market_min:
                status = 'WARN'
            elif score < 5:
                status = 'WARN'
            else:
                status = 'GREEN'
            avr_match = entry.get('name', '')
            avr_source = entry.get('source', '')
            avr_raw = round(raw_price, 2)

        total = round(final_price * volume, 2)

        results.append({
            'num': num,
            'name': name,
            'material_type': mat_type,
            'thickness_mm': thickness,
            'volume': volume,
            'unit': unit,
            'zone': zone,
            'wall_type': wall_type,
            'avr_match': avr_match,
            'avr_source': avr_source,
            'avr_raw_price': avr_raw,
            'final_price_m2': round(final_price, 2),
            'total_price': total,
            'status': status,
            'notes': nb_notes,
        })
        print('  -> ' + status + ' | price=' + str(round(final_price)) + ' rub/m2 | total=' + str(round(total)) + ' rub', flush=True)

    # Save JSON
    out_json = r'C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\04_pricing_results.json'
    with open(out_json, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print('[SAVE] 04_pricing_results.json written', flush=True)

    # Build report
    green = sum(1 for r in results if r['status'] == 'GREEN')
    warn  = sum(1 for r in results if r['status'] == 'WARN')
    red   = sum(1 for r in results if r['status'] == 'RED')
    total_sum = sum(r['total_price'] for r in results)

    lines = []
    lines.append('PHASE 4 -- AVR PRICING REPORT')
    lines.append('Date: ' + date.today().isoformat())
    lines.append('Positions: ' + str(len(results)))
    lines.append('=' * 72)
    for r in results:
        line = (r['num'] + ' | ' + r['material_type'] + ' ' + str(r['thickness_mm']) + 'mm'
                + ' | ' + str(round(r['volume'], 2)) + ' m2'
                + ' | ' + str(round(r['final_price_m2'])) + ' rub/m2'
                + ' | ' + '{:,.0f}'.format(r['total_price']) + ' rub'
                + ' | ' + r['status'])
        lines.append(line)
    lines.append('=' * 72)
    lines.append('TOTAL: {:,.0f} rub'.format(total_sum))
    lines.append('GREEN: ' + str(green) + '  WARN: ' + str(warn) + '  RED: ' + str(red))

    report = '\n'.join(lines)
    out_txt = r'C:\Users\kuklev.d.s\clawd\tenders\muza_demorun\kladka\04_pricing_report.txt'
    with open(out_txt, 'w', encoding='utf-8') as f:
        f.write(report)
    print('[SAVE] 04_pricing_report.txt written', flush=True)
    print('[DONE] TOTAL=' + '{:,.0f}'.format(total_sum) + ' rub | GREEN=' + str(green) + ' WARN=' + str(warn) + ' RED=' + str(red), flush=True)


if __name__ == '__main__':
    main()
