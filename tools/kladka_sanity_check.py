#!/usr/bin/env python3
"""
Sanity check for kladka (masonry) pricing.
Validates pricing.json against price_matrix_kladka.json.

Usage:
  python tools/kladka_sanity_check.py --pricing projects/tender_muza/sections/kladka/pricing_v2.json
"""

import json
import sys
import os
import argparse

MATRIX_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'price_matrix_kladka.json')

# Material type mapping: map various descriptions to matrix keys
MATERIAL_MAP = {
    'kirpich': {'120': 'кирпич_120мм', '250': 'кирпич_250мм'},
    'кирпич': {'120': 'кирпич_120мм', '250': 'кирпич_250мм'},
    'газобетон': {
        '100': 'газобетон_D500_100мм',
        '150': 'газобетон_D500_150мм',
        '200': 'газобетон_D500_200мм',
        '250': 'газобетон_D500_250мм',
        '300': 'газобетон_D500_300мм',
    },
    'газобетон_d600': {
        '200': 'газобетон_D600_200мм',
        '250': 'газобетон_D600_250мм',
    },
    'пгп': {'80': 'ПГП_80мм'},
    'пгпв': {'80': 'ПГПВ_80мм'},
    'ксц': {'190': 'КСЦ_190мм'},
    'ксц_тяжёлый': {'190': 'КСЦ_190мм_тяжёлый'},
}


def detect_material_key(mat_type, name, price):
    """Try to detect the price matrix key from position metadata."""
    mat_lower = (mat_type or '').lower()
    name_lower = (name or '').lower()
    
    # Detect thickness
    thickness = None
    for t in ['100', '120', '150', '190', '200', '250', '300']:
        if t + 'mm' in name_lower or t + 'мм' in name_lower or t + ' mm' in name_lower:
            thickness = t
            break
        if t + 'mm' in mat_lower or t + 'мм' in mat_lower:
            thickness = t
            break
    
    # Detect material
    if 'ксц' in mat_lower or 'ksc' in mat_lower or 'ksr' in mat_lower or 'ksts' in mat_lower or 'бетонный камень' in mat_lower:
        if '2200' in mat_lower or '2200' in name_lower:
            return MATERIAL_MAP.get('ксц_тяжёлый', {}).get(thickness or '190')
        return MATERIAL_MAP.get('ксц', {}).get(thickness or '190')
    if 'пгпв' in mat_lower or 'pgpv' in mat_lower or 'vlagost' in mat_lower:
        return MATERIAL_MAP.get('пгпв', {}).get(thickness or '80')
    if 'пгп' in mat_lower or 'pgp' in mat_lower:
        return MATERIAL_MAP.get('пгп', {}).get(thickness or '80')
    if 'газобетон' in mat_lower or 'gazobeton' in mat_lower or 'газосиликат' in mat_lower:
        if 'd600' in mat_lower or 'D600' in mat_lower:
            return MATERIAL_MAP.get('газобетон_d600', {}).get(thickness or '200')
        return MATERIAL_MAP.get('газобетон', {}).get(thickness or '200')
    if 'кирпич' in mat_lower or 'kirpich' in mat_lower:
        return MATERIAL_MAP.get('кирпич', {}).get(thickness or '120')
    
    return None


def check_pricing(pricing_path, matrix_path=MATRIX_PATH):
    """Run sanity checks on a pricing file."""
    with open(pricing_path, 'r', encoding='utf-8') as f:
        pricing = json.load(f)
    
    with open(matrix_path, 'r', encoding='utf-8') as f:
        matrix = json.load(f)
    
    materials = matrix.get('materials', {})
    positions = pricing.get('positions', [])
    
    issues = []
    warnings = []
    info = []
    
    total_price = 0
    total_volume = 0
    
    for pos in positions:
        num = pos.get('num', '?')
        name = pos.get('name', '?')
        price = pos.get('price_per_unit', 0)
        volume = pos.get('volume', 0)
        mat_type = pos.get('mat_type', '')
        
        total_price += price * volume
        total_volume += volume
        
        mat_key = detect_material_key(mat_type, name, price)
        
        if mat_key and mat_key in materials:
            m = materials[mat_key]
            if price > m['red_flag_high']:
                issues.append(
                    f"[RED FLAG HIGH] {num}: {price} rub/m2 > {m['red_flag_high']} "
                    f"(red flag for {mat_key}). Likely unit error (m3 instead of m2)?")
            elif price < m['red_flag_low']:
                issues.append(
                    f"[RED FLAG LOW] {num}: {price} rub/m2 < {m['red_flag_low']} "
                    f"(suspiciously low for {mat_key})")
            elif price > m['max']:
                warnings.append(
                    f"[ABOVE MAX] {num}: {price} > max {m['max']} for {mat_key}")
            elif price < m['min']:
                warnings.append(
                    f"[BELOW MIN] {num}: {price} < min {m['min']} for {mat_key}")
            else:
                info.append(f"[OK] {num}: {price} rub/m2 in range [{m['min']}-{m['max']}] for {mat_key}")
        else:
            warnings.append(f"[UNKNOWN] {num}: Could not match material type '{mat_type}' to matrix")
    
    # Average check
    if total_volume > 0:
        avg = total_price / total_volume
        info.append(f"[AVG] Weighted average: {avg:.0f} rub/m2")
        if avg > 6000:
            issues.append(f"[AVG HIGH] Average {avg:.0f} > 6000 rub/m2 - suspicious!")
        elif avg > 5000:
            warnings.append(f"[AVG ELEVATED] Average {avg:.0f} > 5000 rub/m2 - check for errors")
    
    return {
        'result': 'FAIL' if issues else ('WARN' if warnings else 'PASS'),
        'issues': issues,
        'warnings': warnings,
        'info': info,
        'total_price': total_price,
        'total_volume': total_volume,
        'avg_price': total_price / total_volume if total_volume > 0 else 0,
    }


def main():
    parser = argparse.ArgumentParser(description='Kladka pricing sanity check')
    parser.add_argument('--pricing', required=True, help='Path to pricing JSON')
    parser.add_argument('--matrix', default=MATRIX_PATH, help='Path to price matrix JSON')
    args = parser.parse_args()
    
    result = check_pricing(args.pricing, args.matrix)
    
    print(f"\n{'='*60}", flush=True)
    print(f"SANITY CHECK RESULT: {result['result']}", flush=True)
    print(f"{'='*60}", flush=True)
    print(f"Total: {result['total_price']:,.0f} rub | Volume: {result['total_volume']:,.0f} m2 | Avg: {result['avg_price']:,.0f} rub/m2", flush=True)
    
    if result['issues']:
        print(f"\n[!!!] ISSUES ({len(result['issues'])}):", flush=True)
        for i in result['issues']:
            print(f"  {i}", flush=True)
    
    if result['warnings']:
        print(f"\n[!] WARNINGS ({len(result['warnings'])}):", flush=True)
        for w in result['warnings']:
            print(f"  {w}", flush=True)
    
    if result['info']:
        print(f"\n[i] INFO:", flush=True)
        for i in result['info']:
            print(f"  {i}", flush=True)
    
    print(flush=True)
    sys.exit(0 if result['result'] != 'FAIL' else 1)


if __name__ == '__main__':
    main()
