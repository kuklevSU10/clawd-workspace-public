import json, sys
sys.stdout = open(sys.stdout.fileno(), mode='w', encoding='utf-8', buffering=1)

with open(r'C:\Users\kuklev.d.s\clawd\tools\vor_all_names.json', encoding='utf-8') as f:
    data = json.load(f)

# Extract rows 154-891 (structural monolith sections: Паркинг + Корпус1 + Корпус2)
section_rows = [p for p in data['positions'] if 154 <= p['row'] <= 891]
print(f'Rows 154-891: {len(section_rows)}')

lines = []
for p in section_rows:
    name_short = p['name'][:100].replace('|', ' ')
    lines.append(f"{p['row']}|{p['code']}|{name_short}|{p['unit']}|{p['qty']}")

out_path = r'C:\Users\kuklev.d.s\clawd\tools\monolit_section_for_opus.txt'
with open(out_path, 'w', encoding='utf-8') as f:
    f.write('row|code|name|unit|qty\n')
    f.write('\n'.join(lines))

print(f'Saved to {out_path}: {len(lines)} rows')
