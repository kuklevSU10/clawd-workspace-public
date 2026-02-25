# -*- coding: utf-8 -*-
"""Parse monolit_section_for_opus.txt and produce monolit_opus_review.json"""
import json
import re
import sys

INPUT = r"C:\Users\kuklev.d.s\clawd\tools\monolit_section_for_opus.txt"
OUTPUT = r"C:\Users\kuklev.d.s\clawd\tools\monolit_opus_review.json"

def parse_qty(s):
    """Convert '4448,7100' -> 4448.71"""
    if not s or s.strip() == '':
        return 0.0
    return float(s.strip().replace(',', '.'))

def code_depth(code):
    """Count dots in code: '3.1.1.1' -> 4 parts"""
    return len(code.split('.'))

def determine_section(row, code):
    """Determine section from code prefix"""
    if code.startswith('3'):
        return 'Паркинг'
    elif code.startswith('4'):
        return 'Корпус1'
    elif code.startswith('5'):
        return 'Корпус2'
    return 'Unknown'

def extract_element_type(name, code):
    """Determine element type from name"""
    name_lower = name.lower()
    if 'лестниц' in name_lower or 'площадк' in name_lower:
        return 'лестница'
    if 'рамп' in name_lower:
        return 'рампа'
    if 'фундаментн' in name_lower or 'фундаметн' in name_lower:
        return 'плита_фундаментная'
    if 'перекрыти' in name_lower:
        return 'перекрытие'
    if 'балк' in name_lower or 'балок' in name_lower or 'балоч' in name_lower:
        return 'балка'
    if 'колонн' in name_lower:
        return 'колонна'
    if 'пилон' in name_lower:
        return 'пилон'
    if 'стен' in name_lower:
        if 'парапет' in name_lower:
            return 'стена_парапет'
        return 'стена'
    if 'деформационн' in name_lower or 'швов' in name_lower:
        return 'деформационный_шов'
    return 'unknown'

def extract_thickness(name):
    """Extract thickness in mm from name like 'толщиной 700мм'"""
    m = re.search(r'толщин\w*\s+(\d+)\s*мм', name)
    if m:
        return int(m.group(1))
    return None

def extract_dimensions(name):
    """Extract dimensions like '400х1200' from name"""
    m = re.search(r'(\d+)\s*[хxХX]\s*(\d+)', name)
    if m:
        return f"{m.group(1)}x{m.group(2)}"
    return None

def extract_rebar_density(name):
    """Extract rebar density from 'К арм.=140кг/м3'"""
    m = re.search(r'арм\.\s*=\s*(\d+)', name)
    if m:
        return int(m.group(1))
    return None

def is_work_position(code, name, unit):
    """
    WORK = main work item (Устройство...) with unit=м3 or м.п.
    Has code depth 4 (like 3.1.1.1) 
    Name starts with 'Устройство'
    """
    depth = code_depth(code)
    name_lower = name.lower().strip()
    # Work items have depth 4 and start with "Устройство" or "Устройство"
    if depth == 4 and name_lower.startswith('устройство'):
        return True
    return False

def is_component(code):
    """COMPONENT = sub-item with code depth 5 (like 3.1.1.1.1)"""
    return code_depth(code) >= 5

def is_header(code, name):
    """HEADER = section header with depth 1-3"""
    depth = code_depth(code)
    return depth <= 3

# Read file
lines = []
with open(INPUT, 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        parts = line.split('|')
        if len(parts) < 5:
            continue
        row_str, code, name, unit, qty_str = parts[0], parts[1], parts[2], parts[3], parts[4]
        # Skip header row
        if row_str == 'row':
            continue
        lines.append({
            'row': int(row_str),
            'code': code.strip(),
            'name': name.strip(),
            'unit': unit.strip(),
            'qty_str': qty_str.strip()
        })

print(f"[INFO] Total lines read: {len(lines)}", flush=True)

# Classify each line and build structures
positions = []
headers = []
components = []

# Build a map: code -> line data for lookups
code_map = {}
for l in lines:
    code_map[l['code']] = l

for l in lines:
    code = l['code']
    name = l['name']
    unit = l['unit']
    row = l['row']
    
    if is_component(code):
        components.append(l)
    elif is_work_position(code, name, unit):
        # Find concrete class from sub-item .1
        sub1_code = code + '.1'
        concrete_class = None
        if sub1_code in code_map:
            sub_name = code_map[sub1_code]['name']
            # Extract concrete class like "В40 F150 W6" or "В30 F100"
            m = re.search(r'[BВ]\s*(\d+)\s*(F\d+)?\s*(W\d+)?', sub_name)
            if m:
                parts_c = []
                parts_c.append(f"В{m.group(1)}")
                if m.group(2):
                    parts_c.append(m.group(2))
                if m.group(3):
                    parts_c.append(m.group(3))
                concrete_class = ' '.join(parts_c)
            # Also try more liberal pattern for complex names
            if not concrete_class:
                m2 = re.search(r'В(\d+)', sub_name)
                if m2:
                    concrete_class = f"В{m2.group(1)}"
                    m3 = re.search(r'F(\d+)', sub_name)
                    if m3:
                        concrete_class += f" F{m3.group(1)}"
                    m4 = re.search(r'W(\d+)', sub_name)
                    if m4:
                        concrete_class += f" W{m4.group(1)}"
        
        pos = {
            'row': row,
            'code': code,
            'name': name,
            'unit': unit,
            'qty': parse_qty(l['qty_str']),
            'section': determine_section(row, code),
            'element_type': extract_element_type(name, code),
            'concrete_class': concrete_class,
            'rebar_density_kg_m3': extract_rebar_density(name)
        }
        
        # Add thickness or dimensions
        thickness = extract_thickness(name)
        if thickness:
            pos['thickness_mm'] = thickness
        dims = extract_dimensions(name)
        if dims:
            pos['dimensions'] = dims
        
        positions.append(pos)
    elif is_header(code, name):
        headers.append({
            'row': row,
            'code': code,
            'name': name
        })
    else:
        # Edge case - not classified
        print(f"[WARN] Unclassified: row={row} code={code} name={name[:60]}", flush=True)

# Count by section
sections = {}
for p in positions:
    s = p['section']
    sections[s] = sections.get(s, 0) + 1

# Volume by section
vol_by_section = {}
for p in positions:
    s = p['section']
    vol_by_section[s] = vol_by_section.get(s, 0.0) + p['qty']

# Count by element type
type_counts = {}
for p in positions:
    t = p['element_type']
    type_counts[t] = type_counts.get(t, 0) + 1

# Volume by element type
vol_by_type = {}
for p in positions:
    t = p['element_type']
    vol_by_type[t] = vol_by_type.get(t, 0.0) + p['qty']

# Notes - anomalies
notes = []
# Check for very small volumes
tiny = [p for p in positions if p['qty'] < 0.1 and p['element_type'] != 'деформационный_шов']
if tiny:
    notes.append(f"Микрообъёмы (<0.1 м3): {len(tiny)} позиций: {', '.join(p['code'] + '=' + str(p['qty']) for p in tiny)}")

# Check for деформационные швы (not м3)
shvy = [p for p in positions if p['element_type'] == 'деформационный_шов']
if shvy:
    notes.append(f"Деформационные швы ({len(shvy)} шт) — единица м.п., не м3. Нужна отдельная расценка.")

# Check for duplicate names in same section with different concrete
for s in ['Паркинг', 'Корпус1', 'Корпус2']:
    sec_pos = [p for p in positions if p['section'] == s]
    seen_names = {}
    for p in sec_pos:
        base = p['name']
        if base in seen_names:
            notes.append(f"Дубль позиции в {s}: '{base[:60]}' — строки {seen_names[base]} и {p['row']}, разный бетон: {code_map.get(seen_names[base][0] if isinstance(seen_names[base], list) else str(seen_names[base])+ '.1', {}).get('name', '?')} vs {p.get('concrete_class', '?')}")
        else:
            seen_names[base] = p['row']

# Check Корпус 2 - has both В40 and В30 for same type
k2_dups = {}
for p in positions:
    if p['section'] == 'Корпус2' and p['element_type'] not in ['деформационный_шов']:
        key = (p['name'], p['element_type'])
        if key not in k2_dups:
            k2_dups[key] = []
        k2_dups[key].append(p)

for key, plist in k2_dups.items():
    if len(plist) > 1:
        concretes = [p.get('concrete_class', '?') for p in plist]
        if len(set(concretes)) > 1:
            notes.append(f"Корпус2: '{key[0][:50]}' — {len(plist)} записей с разным бетоном: {', '.join(concretes)}")

# Large volumes
large = sorted(positions, key=lambda p: p['qty'], reverse=True)[:5]
notes.append(f"Топ-5 позиций по объёму: " + '; '.join(f"{p['code']} ({p['qty']} м3, {p['section']})" for p in large))

opus_notes = ' | '.join(notes)

# Build result
result = {
    'total_work_positions': len(positions),
    'sections': sections,
    'volume_by_section_m3': {k: round(v, 2) for k, v in vol_by_section.items()},
    'element_type_counts': type_counts,
    'volume_by_element_type_m3': {k: round(v, 2) for k, v in vol_by_type.items()},
    'positions': positions,
    'headers': headers,
    'opus_notes': opus_notes
}

# Write JSON
with open(OUTPUT, 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print(f"\n=== SUMMARY ===", flush=True)
print(f"WORK positions: {len(positions)}", flush=True)
print(f"HEADER rows: {len(headers)}", flush=True)
print(f"COMPONENT rows: {len(components)}", flush=True)
print(f"\nPositions by section:", flush=True)
for s, n in sections.items():
    print(f"  {s}: {n} positions, {vol_by_section[s]:.2f} m3", flush=True)
print(f"\nPositions by element_type:", flush=True)
for t, n in sorted(type_counts.items(), key=lambda x: -x[1]):
    print(f"  {t}: {n} positions, {vol_by_type[t]:.2f} m3", flush=True)
print(f"\nOPUS NOTES:", flush=True)
for note in notes:
    print(f"  - {note}", flush=True)
print(f"\nJSON written to: {OUTPUT}", flush=True)
