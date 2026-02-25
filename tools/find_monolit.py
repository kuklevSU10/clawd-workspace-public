"""Find all monolith-related positions in VOR"""
import json, sys
sys.stdout = open(sys.stdout.fileno(), mode='w', encoding='utf-8', buffering=1)

with open(r'C:\Users\kuklev.d.s\clawd\tools\vor_all_names.json', encoding='utf-8') as f:
    data = json.load(f)

keywords = ['монолит', 'железобетон', 'бетон', 'арматур', 'опалубк', 'перекрыт',
            'колонн', 'фундамент', 'ростверк', 'пилон', 'ядро жёсткост',
            'монолитн', 'ж/б', 'ж.б.', 'заливк', 'бетониров']

print("=== МОНОЛИТ-КАНДИДАТЫ ===", flush=True)
monolit_rows = []
for p in data['positions']:
    name_lower = p['name'].lower()
    for kw in keywords:
        if kw in name_lower:
            monolit_rows.append(p)
            print(f"  {p['row']:4d} | {p['code'][:14]:14s} | {p['unit']:6s} | {p['name'][:90]}")
            break

print(f"\nTotal monolith candidates: {len(monolit_rows)}", flush=True)

# Save monolith candidates
with open(r'C:\Users\kuklev.d.s\clawd\tools\vor_monolit_candidates.json', 'w', encoding='utf-8') as f:
    json.dump({'total': len(monolit_rows), 'positions': monolit_rows}, f, ensure_ascii=False, indent=2)

# Also look for section headers (short codes like "4", "4.1", "4.1.1")
print("\n=== СТРУКТУРА РАЗДЕЛОВ ВОР ===", flush=True)
for p in data['positions']:
    code = p['code']
    # Section headers: short codes, no deep nesting
    parts = code.split('.')
    if len(parts) <= 2 and code.strip():
        print(f"  {p['row']:4d} | {code:12s} | {p['name'][:80]}")
