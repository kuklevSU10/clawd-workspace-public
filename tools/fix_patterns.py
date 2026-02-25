import json

with open(r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\bim-semantic-layer\global_patterns.json', encoding='utf-8') as f:
    data = json.load(f)

fixes = {
    'floor_slab': ['пп-', 'пп_', 'пп '],
    'stair_concrete': ['лм-', 'лм_', 'лестничный марш', 'марш лм'],
    'stair_metal': ['лм-м', 'лестница мет'],
    'pipe_sewage': ['кн-', 'к1-', 'кн '],
    'pipe_heating': ['от-', 'т1-', 'т2-', 'от '],
    'pipe_water': ['хвс-', 'гвс-', 'хв-', 'гв-', 'хвс ', 'гвс '],
}

for p in data['patterns']:
    pid = p['id']
    if pid in fixes:
        before = len(p['keywords'])
        additions = [kw for kw in fixes[pid] if kw not in p['keywords']]
        p['keywords'].extend(additions)
        print(pid + ': +' + str(len(additions)) + ' keywords (' + str(before) + ' -> ' + str(len(p['keywords'])) + '): ' + str(additions))

with open(r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\bim-semantic-layer\global_patterns.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print('Saved.')
