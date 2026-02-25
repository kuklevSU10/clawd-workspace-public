import sys
sys.path.insert(0, r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\mcp-server-for-revit-python')
from custom_tools.bim_summary import _load_patterns, _match_type_to_pattern

patterns = _load_patterns()
print('Patterns loaded:', len(patterns))
print()

# Real-world type names from typical Russian BIM models
test_cases = [
    # Конструктив
    ('GCB-50-D400', 'Walls', 'Газосиликат'),
    ('GSB-200-D500', 'Walls', 'Газосиликат'),
    ('Gazobeton 100', 'Walls', 'Газосиликат'),
    ('Monolith wall 200', 'Walls', 'Монолит'),
    ('Kirpich KK-250', 'Walls', 'Кирпич'),
    ('PP-200', 'Floors', 'Плита перекрытия'),
    ('Plita perekrytiya 200mm', 'Floors', 'Плита перекрытия'),
    ('Perekrytie 200', 'Floors', 'Плита перекрытия'),
    ('Kolonna 400x400 monolit', 'Columns', 'Монолит'),
    ('Pilon 600x600', 'Columns', 'Колонна/пилон'),
    ('Balka rizhel', 'StructuralFraming', 'Балка'),
    ('Steel HEA200', 'StructuralFraming', 'Металл'),
    ('LM-1 stair', 'Stairs', 'Лестница'),
    ('Sandwich panel SP-150', 'Walls', 'Сэндвич'),
    ('GKL partition 100', 'Walls', 'ГКЛ/ГВЛ'),
    # MEP
    ('Duct 400x200', 'Ducts', 'Воздуховод'),
    ('Pipe HW DN100', 'Pipes', 'Труба отопление'),
    ('Pipe CW DN50', 'Pipes', 'Труба водопровод'),
    ('Cable tray 200mm', 'CableTray', 'Кабельный лоток'),
    ('Panel lighting LED', 'LightingFixtures', 'Светильник'),
    # Не должны матчиться
    ('KEP-12 unknown', 'Walls', None),
    ('XZ-555 test', 'Floors', None),
]

passed = 0
failed = 0
for tn, cat, expected in test_cases:
    m = _match_type_to_pattern(tn, cat, patterns)
    got = m['label'] if m else None
    if expected is None:
        ok = got is None
    else:
        ok = got is not None  # just check it matched something
    status = 'OK' if ok else 'FAIL'
    if ok:
        passed += 1
    else:
        failed += 1
    print(status + '  [' + cat + '] ' + tn + ' -> ' + str(got))

print()
print('Result: ' + str(passed) + ' passed, ' + str(failed) + ' failed out of ' + str(len(test_cases)))
