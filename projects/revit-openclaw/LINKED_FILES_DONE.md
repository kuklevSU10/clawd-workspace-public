# Linked Files Support — Done ✅

**Date:** 2026-02-23  
**Branch:** feature/linked-files  
**Status:** All 5 steps completed, all files compile OK

---

## Что сделано

### Шаг 1: `custom_tools/_linked_files.py` (NEW)
Вспомогательный модуль с двумя code-builder функциями:

- **`build_linked_files_code()`** — генерирует IronPython код для обнаружения всех linked документов через `FilteredElementCollector(doc).OfClass(DB.RevitLinkInstance)`. Возвращает JSON-список: `[{name, loaded, path, element_count}]`.

- **`build_linked_batch_code(batch_cats, link_title)`** — генерирует IronPython код для сканирования батча категорий в конкретном linked документе. Формат вывода идентичен `_scan_engine._build_batch_code` (совместим с `_build_summary_from_catalog`): `{CategoryName: {total_count, total_volume_m3, total_area_m2, total_length_m, types: [...]}}`.

### Шаг 2: `custom_tools/bim_links.py` (NEW)
Два новых MCP инструмента:

#### `list_linked_files()`
- Параметры: нет
- Возвращает: `{total, loaded, unloaded, links: [{name, loaded, path, element_count}]}`
- Использует `build_linked_files_code()`

#### `bim_catalog_linked(link_title, categories='all')`
- `link_title`: точный Title linked документа (из `list_linked_files`)
- `categories`: `'all'` или comma-separated список (например `'Walls,Floors,Columns'`)
- Батчинг: `MAX_BATCH_SIZE=5` категорий за запрос
- Возвращает: `{link_title, categories: {CatName: {total_count, types: [...]}}, _meta: {...}}`

### Шаг 3: `custom_tools/bim_summary.py` (MODIFIED)
Добавлен параметр `include_links: bool = False`:
- Новые helper-функции: `_tag_summary_source()`, `_merge_summary_into()`, `_make_link_batches()`
- При `include_links=True`: сканирует хост → тегирует breakdown items `source='host'` → получает список linked files → для каждого loaded linked file сканирует все категории батчами → тегирует `source=link_title` → мержит результаты
- Метаданные дополнены: `linked_files_found`, `linked_files_loaded`

### Шаг 4: `custom_tools/bim_catalog.py` (MODIFIED)
Добавлен параметр `include_links: bool = False`:
- При `include_links=False` (по умолчанию): поведение без изменений
- При `include_links=True`: возвращает `{"host": {...}, "linked_files": {"АР.rvt": {...}, "КР.rvt": {...}}}`
- Импортированы `build_linked_files_code`, `build_linked_batch_code`, `MAX_BATCH_SIZE`

### Шаг 5: `custom_tools/__init__.py` (MODIFIED)
```python
from .bim_links import register_bim_links_tools
# в register_custom_tools():
register_bim_links_tools(mcp_server, revit_get_func, revit_post_func, revit_image_func)
```

---

## Файлы изменены

| Файл | Тип изменения |
|------|---------------|
| `custom_tools/_linked_files.py` | СОЗДАН |
| `custom_tools/bim_links.py` | СОЗДАН |
| `custom_tools/bim_summary.py` | ИЗМЕНЁН |
| `custom_tools/bim_catalog.py` | ИЗМЕНЁН |
| `custom_tools/__init__.py` | ИЗМЕНЁН |

---

## Проверка синтаксиса

```
OK: custom_tools\_linked_files.py
OK: custom_tools\bim_links.py
OK: custom_tools\bim_catalog.py
OK: custom_tools\bim_summary.py
OK: custom_tools\__init__.py
```

Runtime import test также прошёл: `build_linked_batch_code(['Walls','Floors'], 'TestModel')` → OK, 3030 chars.

---

## Использование (примеры)

```
# Список linked files в проекте
list_linked_files()

# Каталог элементов в linked файле
bim_catalog_linked(link_title="АР_корпус", categories="all")
bim_catalog_linked(link_title="КР_корпус", categories="Walls,Floors,Columns")

# Каталог хоста + всех linked files
bim_catalog(include_links=True)

# Семантическое резюме хоста + linked files (с source в breakdown)
bim_summary(mode="structural", include_links=True)
```

---

## Технические замечания

- В IronPython строках не используются f-strings (только конкатенация и `.format()`)
- `build_linked_batch_code` использует `CATEGORY_REGISTRY` из `_constants.py` для построения `CAT_MAP` в runtime — не хардкодит OST имена
- Формат вывода IronPython кода для linked файлов идентичен host-сканеру, что обеспечивает совместимость с `_build_summary_from_catalog`
- Обработка ошибок: если linked файл не найден → возвращает `{"error": "Link not found: ..."}`, не крашится
