# HOTFIX_DONE — 3 критических бага BIM MCP

**Дата:** 2026-02-23  
**Ревьюер баги:** Opus (REVIEW_OPUS_V2.md)  
**Исполнитель хотфикса:** Claude (subagent hotfix-3bugs)  
**Статус:** ✅ Все 3 бага исправлены

---

## БАГ 1: bim_export.py — битая кириллица в Excel

**Причина:** Файл содержал двойную UTF-8 кодировку — кириллические строки были  
записаны как байты одной кодировки, интерпретированные и пересохранённые как UTF-8.  
Все строки вида `'Р"СЂСѓРїРїР°'` вместо `'Группа'`.

**Решение:** Полная перезапись `custom_tools/bim_export.py` с правильными  
UTF-8 строками (кодировка `# -*- coding: utf-8 -*-` без BOM).

**Проверка:**
- `python -m py_compile custom_tools\bim_export.py` → OK  
- Все 17 ключевых кириллических строк присутствуют: `Группа`, `ИТОГО`, `Конструктив`,  
  `Архитектура`, `Инженерия`, `Паттерн`, `Наименование`, `Позиция ВОР`, `Единица`,  
  `Расхождение`, `Статус`, `Нет совпадения`, `Наименование работ`, `Итого позиций`,  
  `Категория`, `Ключ`, `Значение` — **ALL PASSED**  
- Excel файл с кириллицей создаётся корректно: `exports/test_cyrillic.xlsx`

---

## БАГ 2: negative_keywords и priority — мёртвый код

**Причина:** `_match_vor_name_to_pattern()` в `vor_vs_bim.py` принимала `reverse_index`  
(плоский dict keyword→pattern_id), который не поддерживал ни `negative_keywords`,  
ни `priority`. Паттерн побеждал "первый найденный", а не "наиболее приоритетный".

**Решение:**

### vor_vs_bim.py — `_match_vor_name_to_pattern`:
- Сигнатура изменена: принимает `patterns` (список) вместо `reverse_index`
- Добавлена проверка `negative_keywords` — паттерн пропускается если совпадает
- Добавлена сортировка кандидатов по `(priority DESC, best_kw_len DESC)`
- Вызов обновлён: передаётся `patterns_sorted` (отсортированный по priority)
- `_build_reverse_index` сохранён (используется в других местах), но улучшен:  
  теперь вставляет паттерны в порядке убывания priority

### bim_summary.py — `_match_type_to_pattern`:
- Рефакторинг: теперь собирает всех кандидатов, а не возвращает первый совпавший
- Добавлена проверка `negative_keywords`
- Сортировка кандидатов по `(priority DESC, keyword_length DESC)`
- Regex-совпадения также участвуют в кандидатах (с kw_len=0)

### bim_vor_generate.py:
- Удалён неиспользуемый импорт `_build_reverse_index`

**Проверка:**
```
"монолитные стены б25"  → monolith_concrete ✓
"газобетонные блоки d500" → aac_block ✓
"профиль гкл cd 60"    → gypsum_partition ✓ (НЕ metal_structure — negative_kw сработал)
```
Сигнатура функции: `['vor_name_lower', 'patterns']` — ✅ patterns вместо reverse_index

---

## БАГ 3: Несовместимость формата bim_summary → Excel

**Причина:** `_write_summary_sheet()` ожидала `group_data` как list или dict с ключом  
`'patterns'`, но `bim_summary` возвращает `{sub_key: {label, total_count, total_volume_m3, ...}}`.  
Код делал `group_data.get('patterns', [])` → возвращался пустой список → лист пустой.  
Также использовались неверные ключи: `volume_m3` вместо `total_volume_m3`, `count` вместо `total_count`.

**Решение:** Полная переработка `_write_summary_sheet` под реальный формат bim_summary:
```python
# Теперь правильно итерируется:
for sub_key, pdata in group_data.items():
    vol   = pdata.get('total_volume_m3', 0)   # было: volume_m3
    area  = pdata.get('total_area_m2',   0)   # было: area_m2
    count = pdata.get('total_count',     0)   # было: count
    # + добавлена колонка Паттерн (sub_key) и Наименование (label)
```

**Дополнительно:**
- Добавлена колонка `Паттерн` (pattern sub_key) — теперь 7 колонок вместо 6
- Корректно игнорируются `_meta`, `_unrecognized` (начинаются с `_`)
- `_write_catalog_sheet`: исправлена обработка `types` как list (теперь берёт `len(list)`)
- `_write_vor_positions_sheet`: исправлен ключ `bim_types` (list) → берёт первый элемент

**Проверка:**
```
_write_summary_sheet(ws, fake_bim_summary):
  Row 4: ['Конструктив (Structural)', None, None, ...]  ← group header
  Row 5: ['structural', 'monolith', 'Monolith Concrete', 1234.56, 0.0, 0.0, 45]  ← data
  36 non-empty cells written
BUG 3 FIX: VERIFIED OK
```
Excel файл с тестовыми данными: `exports/test_bim_summary.xlsx`

---

## Итоговая проверка

```
python -m py_compile custom_tools\bim_export.py    → OK
python -m py_compile custom_tools\vor_vs_bim.py    → OK
python -m py_compile custom_tools\bim_summary.py   → OK
python -m py_compile custom_tools\bim_vor_generate.py → OK
```

**Все 3 критических бага устранены. Система готова к тестированию на реальном тендере.**

---

## Изменённые файлы

| Файл | Что изменено |
|------|-------------|
| `custom_tools/bim_export.py` | Полная перезапись: кириллица, _write_summary_sheet, _write_catalog_sheet, _write_vor_positions_sheet |
| `custom_tools/vor_vs_bim.py` | _match_vor_name_to_pattern (приоритет + negative_kw), _build_reverse_index (приоритет), вызов обновлён |
| `custom_tools/bim_summary.py` | _match_type_to_pattern (приоритет + negative_kw) |
| `custom_tools/bim_vor_generate.py` | Удалён неиспользуемый импорт _build_reverse_index |
