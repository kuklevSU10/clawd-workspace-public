# -*- coding: utf-8 -*-
"""Проверяет синтаксис всего генерируемого IronPython кода через compile()"""
import sys, ast
sys.path.insert(0, r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\mcp-server-for-revit-python')

from custom_tools.bim_catalog import _build_batch_code, ALL_CATEGORIES, CAT_BATCHES
from custom_tools.bim_inspect import (
    _build_inspect_by_id_code,
    _build_inspect_by_type_name_code,
)
from custom_tools.bim_search import _build_search_code, _build_colorize_code
from custom_tools.bim_summary import _load_patterns

errors = []
tests_run = 0

def check_syntax(label, code):
    global tests_run
    tests_run += 1
    try:
        ast.parse(code)
        print('OK   ' + label)
    except SyntaxError as e:
        errors.append((label, str(e)))
        print('FAIL ' + label + ' -> ' + str(e))

# bim_catalog: all batches
for i, batch in enumerate(CAT_BATCHES):
    valid = [c for c in batch if c in ALL_CATEGORIES]
    code = _build_batch_code(valid, ALL_CATEGORIES, False)
    check_syntax('bim_catalog batch_' + str(i) + ' no_params', code)
    code2 = _build_batch_code(valid, ALL_CATEGORIES, True)
    check_syntax('bim_catalog batch_' + str(i) + ' with_params', code2)

# bim_inspect: by element_id
code = _build_inspect_by_id_code(12345, 200)
check_syntax('bim_inspect by_id', code)

code = _build_inspect_by_id_code(99999, 50)
check_syntax('bim_inspect by_id limit50', code)

# bim_inspect: by type_name with various strings
for tn in ['GCB-50-D400', u'\u0413\u0421\u0411-50', 'Wall type "double"']:
    code = _build_inspect_by_type_name_code('Walls', tn, 200)
    check_syntax('bim_inspect by_type_name [' + tn[:20] + ']', code)

# bim_search: various filter combos
filter_sets = [
    [{'param': 'type_name', 'op': 'contains', 'value': 'GSB'}],
    [{'param': 'volume', 'op': 'gt', 'value': 0.5}, {'param': 'level', 'op': 'eq', 'value': '1 floor'}],
    [{'param': 'Material', 'op': 'is_empty'}],
    [{'param': 'width', 'op': 'lte', 'value': 0.1}, {'param': 'type_name', 'op': 'not_contains', 'value': 'test'}],
]
for i, filters in enumerate(filter_sets):
    code = _build_search_code('Walls', filters, None, 500)
    check_syntax('bim_search filters_' + str(i), code)
    code2 = _build_search_code('Floors', filters, ['Material', 'Width'], 100)
    check_syntax('bim_search with_return_params_' + str(i), code2)

# bim_search: colorize
code = _build_colorize_code([1, 2, 3, 100, 200], (255, 0, 0))
check_syntax('bim_search colorize_red', code)
code2 = _build_colorize_code(list(range(50)), (0, 128, 255))
check_syntax('bim_search colorize_blue_50ids', code2)

print()
print('Tests run: ' + str(tests_run))
print('Passed: ' + str(tests_run - len(errors)))
print('Failed: ' + str(len(errors)))
if errors:
    print()
    print('FAILURES:')
    for label, err in errors:
        print('  ' + label + ': ' + err)
