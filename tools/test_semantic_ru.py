# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\mcp-server-for-revit-python')
from custom_tools.bim_summary import _load_patterns, _match_type_to_pattern

patterns = _load_patterns()
print('Patterns loaded: ' + str(len(patterns)))
print()

test_cases = [
    # (type_name, category, should_match: True/False)
    # --- Конструктив ---
    (u'\u0413\u0421\u0411-50-D400', 'Walls', True),           # ГСБ-50-D400
    (u'\u0413\u0430\u0437\u043e\u0431\u0435\u0442\u043e\u043d 100\u043c\u043c', 'Walls', True),  # Газобетон 100мм
    (u'\u041c\u043e\u043d\u043e\u043b\u0438\u0442 200\u043c\u043c', 'Walls', True),   # Монолит 200мм
    (u'\u041c\u043e\u043d\u043e\u043b\u0438\u0442\u043d\u0430\u044f \u0441\u0442\u0435\u043d\u0430', 'Walls', True),  # Монолитная стена
    (u'\u041a\u0438\u0440\u043f\u0438\u0447 250\u043c\u043c', 'Walls', True),        # Кирпич 250мм
    (u'\u041f\u041f-200', 'Floors', True),                     # ПП-200
    (u'\u041f\u043b\u0438\u0442\u0430 \u043f\u0435\u0440\u0435\u043a\u0440\u044b\u0442\u0438\u044f 200', 'Floors', True),  # Плита перекрытия 200
    (u'\u041f\u0435\u0440\u0435\u043a\u0440\u044b\u0442\u0438\u0435 200\u043c\u043c', 'Floors', True),  # Перекрытие 200мм
    (u'\u041a\u043e\u043b\u043e\u043d\u043d\u0430 400x400', 'Columns', True),        # Колонна 400x400
    (u'\u041f\u0438\u043b\u043e\u043d 600x600', 'Columns', True),                   # Пилон 600x600
    (u'\u0411\u0430\u043b\u043a\u0430 \u0420\u0438\u0433\u0435\u043b\u044c', 'StructuralFraming', True),  # Балка Ригель
    (u'\u041c\u0435\u0442\u0430\u043b\u043b\u043e\u043a\u043e\u043d\u0441\u0442\u0440\u0443\u043a\u0446\u0438\u0438', 'StructuralFraming', True),  # Металлоконструкции
    (u'\u041b\u041c-1', 'Stairs', True),                       # ЛМ-1
    (u'\u041b\u0435\u0441\u0442\u043d\u0438\u0447\u043d\u044b\u0439 \u043c\u0430\u0440\u0448', 'Stairs', True),  # Лестничный марш
    (u'\u0421\u044d\u043d\u0434\u0432\u0438\u0447-\u043f\u0430\u043d\u0435\u043b\u044c 150', 'Walls', True),  # Сэндвич-панель 150
    (u'\u0413\u041a\u041b 100\u043c\u043c', 'Walls', True),    # ГКЛ 100мм
    (u'\u0413\u0412\u041b \u043f\u0435\u0440\u0435\u0433\u043e\u0440\u043e\u0434\u043a\u0430', 'Walls', True),  # ГВЛ перегородка
    # --- MEP ---
    (u'\u0412\u043e\u0437\u0434\u0443\u0445\u043e\u0432\u043e\u0434 400x200', 'Ducts', True),  # Воздуховод 400x200
    (u'\u0422\u0440\u0443\u0431\u0430 \u041e\u0422 \u0414\u041d100', 'Pipes', True),   # Труба ОТ ДН100
    (u'\u0422\u0440\u0443\u0431\u0430 \u0425\u0412\u0421-50', 'Pipes', True),          # Труба ХВС-50
    (u'\u0422\u0440\u0443\u0431\u0430 \u0413\u0412\u0421-25', 'Pipes', True),          # Труба ГВС-25
    (u'\u041a\u0430\u043d\u0430\u043b\u0438\u0437\u0430\u0446\u0438\u044f \u041a\u041d-100', 'Pipes', True),  # Канализация КН-100
    (u'\u041b\u043e\u0442\u043e\u043a \u043a\u0430\u0431\u0435\u043b\u044c\u043d\u044b\u0439 200', 'CableTray', True),  # Лоток кабельный 200
    (u'\u0421\u0432\u0435\u0442\u0438\u043b\u044c\u043d\u0438\u043a LED', 'LightingFixtures', True),  # Светильник LED
    (u'\u0420\u0430\u0434\u0438\u0430\u0442\u043e\u0440 \u043f\u0430\u043d\u0435\u043b\u044c\u043d\u044b\u0439', 'MechanicalEquipment', True),  # Радиатор панельный
    # --- Не должны матчиться ---
    (u'\u041a\u042d\u041f-12', 'Walls', False),               # КЭП-12 (неизвестно)
    (u'\u0422\u0415\u0421\u0422 \u0443\u0434\u0430\u043b\u0438\u0442\u044c', 'Floors', False),  # ТЕСТ удалить
]

passed = 0
failed = 0
for tn, cat, should_match in test_cases:
    m = _match_type_to_pattern(tn, cat, patterns)
    got_match = m is not None
    ok = got_match == should_match
    if ok:
        passed += 1
    else:
        failed += 1
    result = 'OK  ' if ok else 'FAIL'
    match_info = (m['label'] if m else 'NO MATCH')
    print(result + ' [' + cat[:15].ljust(15) + '] ' + tn + ' -> ' + match_info)

print()
print('Result: ' + str(passed) + '/' + str(len(test_cases)) + ' passed, ' + str(failed) + ' failed')
