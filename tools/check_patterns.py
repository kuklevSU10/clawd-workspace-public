import json
with open(r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\bim-semantic-layer\global_patterns.json', encoding='utf-8') as f:
    data = json.load(f)
print('Total patterns:', len(data['patterns']))
print()
for p in data['patterns']:
    print(f"  [{p['group']}] {p['id']}: {p['label']}")
