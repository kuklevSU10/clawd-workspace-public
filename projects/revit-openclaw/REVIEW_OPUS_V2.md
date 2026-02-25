# Ревью v2 — после рефакторинга

> Дата: 2026-02-23 | Ревьюер: Opus | Версия: после большого рефакторинга
> Предыдущая оценка: 7.5/10

---

## 1. Итог первого ревью: что исправлено

### P0 — Критические

| # | Замечание | Статус | Комментарий |
|---|----------|--------|-------------|
| P0-1 | Конвертация единиц в model_info.py (room area, elevation) | ✅ Исправлено | `elevation * 0.3048` и `area * 0.09290304` — теперь корректно. Точные коэффициенты. |
| P0-2 | Transaction safety в bim_search colorize | ✅ Исправлено | Добавлен `try/except` с `t.RollBack()` и `t.HasStarted()`. Образцовая реализация. |
| P0-3 | bim_inspect(type_id) — категорийный фильтр | ⚠️ Частично | Фильтр добавлен, но **только если передан `category`**. Без category по-прежнему сканирует все элементы модели. Ошибка: пользователь может вызвать `bim_inspect(type_id=12345)` без category — timeout на больших моделях. |
| P0-4 | bim_audit(duplicates) — ограничить категории | ✅ Исправлено | Теперь 4 категории (Walls, Floors, Columns, StructuralFraming), результаты capped на 200. |

### P1 — Важные

| # | Замечание | Статус | Комментарий |
|---|----------|--------|-------------|
| P1-5 | Единый CAT_MAP → _constants.py | ⚠️ Частично | `_constants.py` создан с `CATEGORY_REGISTRY` (31 категория) и точными коэффициентами. **Но** 5 файлов всё ещё содержат hardcoded CAT_MAP в IronPython строках: `bim_volumes.py` (6 кат.), `bim_report.py` (6 кат.), `bim_to_vor.py` (6 кат.), `bim_audit.py` (4 кат.), `bim_search.py` (20 кат. в `CAT_MAP_SEARCH`), `bim_inspect.py` (16 кат. в `CAT_MAP_INSPECT`). CATEGORY_REGISTRY импортируется, но **не используется** для генерации IronPython-кода в этих файлах. Дублирование уменьшилось (bim_catalog, bim_summary, bim_links используют CATEGORY_REGISTRY), но не устранено. |
| P1-6 | Конфликты паттернов (марш/beam, профиль/metal) | ⚠️ Частично | `structural_beam` больше не содержит "марш" в keywords — конфликт устранён. `metal_structure` имеет `negative_keywords: ["гкл", "кнауф"]`. `gypsum_partition` добавлены "профиль гкл", "ud профиль" etc. **Но** negative_keywords и priority **не используются в коде матчинга**! Данные добавлены в JSON, но `_match_type_to_pattern()` их игнорирует. |
| P1-7 | Linked файлы — read-only поддержка | ✅ Исправлено | Полноценная реализация: `_linked_files.py`, `bim_links.py` (list + catalog), `bim_catalog(include_links=True)`, `bim_summary(include_links=True)`. Батчинг, error handling, source tagging. Превосходит ожидания. |
| P1-8 | Группировка по уровням в bim_summary | ✅ Исправлено | `group_by_level=True` с `_build_level_batch_code()`. Множественные fallback для определения уровня (LEVEL_PARAM → FAMILY_LEVEL_PARAM → LevelId). Отличная реализация. |
| P1-9 | Точные коэффициенты конвертации | ✅ Исправлено | `FT3_TO_M3 = 0.028316846592`, `FT2_TO_M2 = 0.09290304` — везде, включая IronPython строки. |

### P2 — Желательные

| # | Замечание | Статус | Комментарий |
|---|----------|--------|-------------|
| P2-10 | IronPython скрипты в отдельные файлы | ❌ Не сделано | Код по-прежнему в строковых литералах. Ожидаемо — трудозатраты 4-6 часов. |
| P2-11 | Валидация входных данных | ✅ Исправлено | `_validation.py` с 4 функциями: `validate_filters`, `validate_element_id`, `validate_vor_data`, `validate_category`. Используется в `bim_search` и `bim_inspect`. |
| P2-12 | Экспорт в Excel | ✅ Исправлено | `bim_export.py` с авто-определением формата (summary/catalog/vor_vs_bim/vor_generate/generic). Стилизация, колонки, freeze panes. |
| P2-13 | Negative keywords и приоритеты в Semantic Layer | ⚠️ Частично | Данные добавлены в JSON (4 паттерна с negative_keywords, 6 уровней priority: 8-20), **но matcher их не использует**. |
| P2-14 | Тестовый набор type_name для валидации | ❌ Не сделано | Нет тестов. |
| P2-15 | Output size limit в code_execution.py | ❌ Не сделано | |

### P3 — Nice-to-have

| # | Замечание | Статус | Комментарий |
|---|----------|--------|-------------|
| P3-16 | Revit-level фильтрация в bim_search | ❌ Не сделано | По-прежнему Python-level фильтрация. |
| P3-17 | Унификация возвращаемых типов | ❌ Не сделано | `bim_report` по-прежнему возвращает `str`, остальные — `dict`. |
| P3-18 | Добавить недостающие паттерны | ✅ Исправлено | С 62 до 77 паттернов (+15). Добавлены группы: architectural.doors, architectural.windows (внутренние/наружные), expanded MEP. |
| P3-19 | Документировать ограничения | ❌ Не проверял | |

**Итого: 7 из 15 полностью исправлено, 4 частично, 4 не сделано.**

---

## 2. Качество новых инструментов

### _constants.py — 7/10

**Плюсы:**
- Правильная идея — единый источник истины для категорий, коэффициентов, лимитов
- 31 категория с метаданными (has_volume, has_area, has_length)
- Точные коэффициенты конвертации
- Вынесены магические числа (MAX_BATCH_SIZE, DEFAULT_SEARCH_LIMIT, AUDIT_DUPLICATE_CATEGORIES)

**Проблемы:**
- CATEGORY_REGISTRY имеет формат `{name: {ost, has_volume, has_area, has_length}}`, а ALL_CATEGORIES в bim_catalog — `{name: (ost, has_vol, has_area, has_len)}` (tuple). Два параллельных формата одних и тех же данных.
- `CAT_MAP_SEARCH` в bim_search.py (20 кат.) и `CAT_MAP_INSPECT` в bim_inspect.py (16 кат.) — по-прежнему локальные. Могли бы генерироваться из CATEGORY_REGISTRY: `{k: v['ost'] for k, v in CATEGORY_REGISTRY.items()}`.
- `AUDIT_DUPLICATE_CATEGORIES` и `AUDIT_MAX_DUPLICATES` определены в _constants.py, но bim_audit.py **не использует их** — у него свой hardcoded список в IronPython строке.

### _scan_engine.py — 8/10

**Плюсы:**
- Правильно извлечён из bim_catalog — устраняет циклическую зависимость
- Чистый API: `_build_batch_code(batch_cats, cat_map, include_params)`
- Используется в bim_catalog и bim_summary

**Проблемы:**
- Принимает `cat_map` как аргумент, но bim_catalog передаёт ALL_CATEGORIES (tuple format), а не CATEGORY_REGISTRY (dict format). Два формата живут параллельно.
- Нет аналогичного переиспользования для bim_volumes, bim_report, bim_to_vor — каждый из них по-прежнему имеет свой inline IronPython код.

### _linked_files.py + bim_links.py — 9/10

**Плюсы:**
- Элегантная архитектура: code builder (`_linked_files.py`) отдельно от MCP tool (`bim_links.py`)
- `build_linked_files_code()` — обнаружение linked docs с count элементов
- `build_linked_batch_code()` — сканирование категорий в linked doc, формат совместим с _scan_engine
- Правильная обработка unloaded links
- Интеграция в bim_catalog (`include_links=True`) и bim_summary (`include_links=True`)
- `_tag_summary_source()` и `_merge_summary_into()` в bim_summary — корректное слияние данных из host и linked files

**Проблемы:**
- `build_linked_batch_code` дублирует ~80% логики из `_build_batch_code` в _scan_engine.py. Отличие: `FilteredElementCollector(link_doc)` вместо `FilteredElementCollector(doc)`. Можно было параметризовать scan_engine одним аргументом `doc_expression`.
- `group_by_level` для linked files не поддерживается (документировано в bim_summary комментарием, но пользователь может не заметить)

### bim_vor_generate.py — 7/10

**Плюсы:**
- Генерирует ВОР позиции из BIM модели автоматически
- Фильтрация по группам (structural/architectural/mep)
- Подбор единицы измерения (м3/м2/м/шт) по canonical unit паттерна
- Сортировка: structural first, затем по volume descending
- Человекочитаемые русские единицы (м3, м2, пог.м, шт)

**Проблемы:**
- `_fetch_bim_summary()` вызывается целиком (все 30 категорий в 6 батчей) для каждого вызова. Нет кэширования — при повторных вызовах 6 HTTP запросов к Revit каждый раз.
- `min_volume` фильтрует по `vol_value` (уже сконвертированному), но не документирует единицы. `min_volume=0.5` — это 0.5 м3? м2? шт? Зависит от паттерна.
- Связь pattern_id ↔ группа реализована через линейный поиск `for pid, pat in id_to_pattern.items(): if pat.get("group", "") == group_str`. Неэффективно, но при 77 паттернах некритично.
- `bim_types` обрезается до 10 — нет документации почему.

### vor_vs_bim.py — 8/10

**Плюсы:**
- Полностью переписан с keyword-based matching на semantic patterns
- `_build_reverse_index()` — keyword → pattern_id, быстрый lookup
- `_match_vor_name_to_pattern()` — longest match wins (правильная эвристика)
- `_extract_bim_vol_for_unit()` — умный подбор BIM метрики по единице ВОР (м3/м2/пог.м)
- Трёхуровневый результат: matches (ok), red_flags (расхождение), missing_in_vor
- `missing_in_vor` — позиции в BIM которых нет в ВОР (критически важно для тендеров!)

**Проблемы:**
- **keyword index не использует negative_keywords**. Если тип "Профиль ГКЛ CD 60" содержит keyword "профиль" (metal_structure), negative_keyword "гкл" (metal_structure) должен исключить совпадение. Но `_build_reverse_index` и `_match_vor_name_to_pattern` их не проверяют.
- **priority не используется**. Reverse index хранит первый попавшийся pattern для ключевого слова. При конфликтах должен побеждать pattern с большим priority.
- `_fetch_bim_summary()` делает полное сканирование модели (6 HTTP запросов). Для сравнения 10 позиций ВОР это overkill — но альтернативы нет без кэша.
- `tolerance` по умолчанию 3% — жёстковато для строительства (типично 5-10% допуск).

### bim_query.py — 6/10

**Плюсы:**
- NL парсинг на русском и английском
- `_extract_category_from_query` — 18 маппингов keyword → category
- Извлечение уровня, высоты, диаметра из текста
- Составные фильтры: keyword + level + height/diameter
- Возврат `interpreted` — показывает как запрос был распарсен (transparency)

**Проблемы:**
- **Default category "Walls"** — если не удалось распознать категорию, молча ищет в стенах. Правильнее: сообщить пользователю что категория не определена.
- **Односложный парсинг**. Запрос "покажи все газобетонные перегородки на 2 этаже высотой больше 3м" корректно разберёт газобетон, 2 этаж, >3м. Но "двери без маркировки на уровне 1" — `is_empty` для маркировки не поддерживается в NL.
- **Нет обработки множественного числа и падежей**: "стен" ловит "стены", но "балки" не попадёт в "балка".
- **Нет fuzzy matching**: опечатка "газобитон" вместо "газобетон" — не найдёт.
- Regex для уровня: `r'на\s+(\d+)\s*[-\u0435\u0433\u043e\u043c]+\s*этаж'` — unicode escapes вместо кириллицы, трудно читать. Работает ли реально? Нужны тесты.
- `_extract_height_filter` фильтрует по `length` — но для стен height ≠ length (в Revit height может быть Unconnected Height, Base Offset, etc.)

### bim_export.py — 7/10

**Плюсы:**
- Автоопределение формата данных (`_detect_data_type`)
- 5 типов writer'ов: summary, vor_comparison, vor_positions, catalog, generic
- Цветовая индикация в vor_comparison (зелёный/красный/жёлтый)
- Стили: header fill, column widths, bold, freeze panes
- Итоговые строки

**Проблемы:**
- **Кодировка кириллицы битая**. В файле BOM + замены типа `"Р"СЂСѓРїРїР°"` вместо `"Группа"`, `"Р•РґРёРЅРёС†Р°"` вместо `"Единица"`. Это значит headers в Excel будут нечитаемые. Критический баг! Вероятно файл был сохранён с неправильной кодировкой или был повреждён при копировании.
- `_write_summary_sheet` ожидает `data.structural` как list (iterates `for pat in patterns`), но `bim_summary` возвращает dict (`{sub_key: {label, total_count, ...}}`). Несовместимость форматов — sheet будет пустой или с ошибкой.
- `_write_catalog_sheet` пишет `cat_data.get('types')` в ячейку — но types это list of dicts, а не число. В Excel будет `[{'name': '...', 'count': ...}]`.
- `_write_vor_positions_sheet` ищет `pos.get('bim_type')`, но `bim_vor_generate` возвращает `bim_types` (множественное число, list). Несоответствие ключей.
- Нет обработки больших данных — 10000 строк bim_search результатов создадут огромный Excel без пагинации.

### _validation.py — 8/10

**Плюсы:**
- Чистый API: каждая функция возвращает None (OK) или строку ошибки
- Проверка операторов: полный список `valid_ops`
- Проверка структуры dict'ов в filters
- `validate_vor_data` — проверка JSON + array + обязательное поле name

**Проблемы:**
- `validate_element_id` проверяет `isinstance(element_id, int)` — но MCP может передать float (42.0), что тоже валидный ID
- `validate_vor_data` не проверяет наличие `volume` и `unit` (необходимы для vor_vs_bim)
- `validate_category` определена но **нигде не используется** в коде инструментов. Мёртвый код.
- Нет `validate_category_list` для bim_volumes/bim_catalog

---

## 3. Новые проблемы обнаруженные при ревью

### P0 — Критические

**3.1 Кириллица в bim_export.py повреждена**

Файл `bim_export.py` содержит битую кириллицу в строковых литералах (заголовки Excel). Все русские строки типа `'Группа'`, `'Единица'`, `'Объём м3'` отображаются как `'Р"СЂСѓРїРїР°'`. Если экспорт в Excel будет использован на тендере — заголовки будут нечитаемы.

**Причина:** Файл вероятно был записан в UTF-8 но BOM marker указывает на другую кодировку, или произошла двойная конвертация (UTF-8 → CP1251 → UTF-8).

**Исправление:** Перезаписать файл с корректной кодировкой UTF-8 без BOM, или использовать ASCII-only строки + таблицу переводов.

**3.2 negative_keywords и priority не работают**

Данные есть в global_patterns.json (4 паттерна с negative_keywords, 6 уровней priority), но:
- `_match_type_to_pattern()` в bim_summary.py **не проверяет negative_keywords**
- `_build_reverse_index()` в vor_vs_bim.py **не учитывает priority** (first wins вместо highest priority wins)
- `_match_vor_name_to_pattern()` **не проверяет negative_keywords**

Это означает:
- Тип "Профиль ГКЛ CD 60" может быть классифицирован как `metal_structure` вместо `gypsum_partition` (negative_keyword "гкл" не проверяется)
- При конфликте keywords побеждает первый по порядку в JSON, а не по priority

**Исправление:** ~30 минут — добавить 3-5 строк в `_match_type_to_pattern()`:
```python
# After keyword match, check negative_keywords
neg = pattern.get("negative_keywords", [])
if neg and any(nk in tn_lower for nk in neg):
    continue  # Skip this pattern
```
И отсортировать patterns по priority DESC перед matching.

### P1 — Важные

**3.3 Несовместимость форматов между bim_summary и bim_export**

`_write_summary_sheet()` ожидает данные в формате `{structural: [{label, volume_m3, ...}]}` (list of patterns), но bim_summary возвращает `{structural: {monolith: {label, total_volume_m3, breakdown: [...]}, ...}}` (nested dict of groups). Excel export для summary **не будет работать** без доработки writer'а или промежуточного преобразования.

**3.4 Дублирование IronPython кода в _linked_files.py vs _scan_engine.py**

`build_linked_batch_code()` в _linked_files.py — это ~80% копия `_build_batch_code()` в _scan_engine.py. Единственное отличие: `FilteredElementCollector(link_doc)` вместо `FilteredElementCollector(doc)`. При будущих изменениях логики сканирования нужно будет менять в двух местах.

**3.5 ALL_CATEGORIES в bim_catalog.py дублирует CATEGORY_REGISTRY**

`bim_catalog.py` определяет свой `ALL_CATEGORIES` (30 категорий в tuple format), хотя `CATEGORY_REGISTRY` в _constants.py содержит 31 категорию в dict format. Два источника истины для одних и тех же данных в разных форматах.

**3.6 _load_patterns() определена в трёх местах**

- `vor_vs_bim.py` — определяет `_load_patterns()`
- `bim_summary.py` — определяет свою `_load_patterns()`
- `bim_vor_generate.py` — импортирует из `vor_vs_bim`

Два файла имеют свою копию, один переиспользует. Можно вынести в `_patterns.py`.

**3.7 read_params() дублирована 3 раза в bim_inspect.py**

Не исправлено с первого ревью. Тело функции идентично в:
- `_build_inspect_by_id_code()`
- `_build_inspect_by_type_name_code()`
- inline блок для type_id

### P2 — Заметные

**3.8 bim_query регрессия: default Walls**

Если NL парсер не распознал категорию, молча fallback на "Walls". Пользователь может спросить "покажи все светильники" — `_extract_category_from_query` найдёт "светильник" → "LightingFixtures". Но "покажи все розетки" → не найдено → Walls. Результат: поиск розеток среди стен без ошибки.

**3.9 bim_vor_generate импортирует private функции из vor_vs_bim**

```python
from .vor_vs_bim import _load_patterns, _build_reverse_index, _fetch_bim_summary, PATTERNS_PATH
```
Подчёркивание означает private. Изменение внутренней реализации vor_vs_bim сломает bim_vor_generate.

**3.10 Нет кэширования BIM данных между вызовами**

`_fetch_bim_summary()` делает полное сканирование модели (6 HTTP запросов, ~30-60 сек) при каждом вызове `vor_vs_bim` или `bim_vor_generate`. Если пользователь сначала генерирует ВОР, потом сравнивает с внешним ВОР — 12 запросов для одной и той же модели. Для одного пользователя терпимо, но раздражает.

---

## 4. Общая оценка: 8.5 / 10

### Что улучшилось (7.5 → 8.5):
- **+0.5**: Linked files — критическая функция для production, реализована качественно
- **+0.3**: Level grouping — необходимо для ВОР, работает
- **+0.2**: Валидация, единые константы, _scan_engine — архитектура стала чище
- **+0.2**: Новые инструменты (vor_generate, query, export) — расширяют возможности
- **-0.2**: Новые баги (битая кириллица в export, неработающие negative_keywords/priority)

### Оценка по направлениям:

| Направление | Оценка | Комментарий |
|-------------|--------|-------------|
| Архитектура | 8/10 | Два слоя чётко разделены. _constants, _scan_engine, _validation — правильные абстракции. Но дублирование всё ещё значительное. |
| Функциональность | 9/10 | 13 MCP инструментов покрывают полный цикл: scan → classify → compare → generate → export. Linked files, level grouping, NL search. |
| Код | 7/10 | Дублирование CAT_MAP (5 файлов), read_params (3 раза), _load_patterns (2 файла). IronPython в строках — техдолг. Битая кодировка в export. |
| Semantic Layer | 8/10 | 77 паттернов, 4 группы. Покрытие хорошее. Но negative_keywords и priority — мёртвый код. |
| Production-readiness | 7/10 | Нужно: починить кодировку в export, подключить negative_keywords, устранить дублирование ALL_CATEGORIES. |

---

## 5. Готовность к production

### Что готово к использованию СЕЙЧАС:

| Инструмент | Готовность | Комментарий |
|------------|-----------|-------------|
| bim_catalog | ✅ Production | Надёжный, с linked files, батчинг |
| bim_summary | ✅ Production | Семантические группы, linked files, by_level |
| bim_inspect | ✅ Production | Три режима поиска, параметры |
| bim_search | ✅ Production | Фильтры, colorize с safe transactions |
| list_linked_files | ✅ Production | Простой и надёжный |
| bim_catalog_linked | ✅ Production | Полное сканирование linked |
| bim_audit | ✅ Production | 3 проверки, bounded results |
| bim_volumes | ⚠️ Legacy | Избыточен — bim_catalog делает больше |
| bim_report | ⚠️ Legacy | Markdown, 6 категорий — заменяется bim_export |
| bim_to_vor | ⚠️ Legacy | Требует ручных маппингов, заменён bim_vor_generate |
| vor_vs_bim | ⚠️ Нужна доработка | Семантический матчинг работает, но без negative_keywords возможны ошибки классификации |
| bim_vor_generate | ⚠️ Нужна доработка | Генерирует позиции, но min_volume неоднозначен |
| bim_query | ⚠️ Beta | NL парсинг базовый; silent fallback на Walls — опасен |
| bim_export_excel | ❌ Не готов | Битая кириллица, несовместимость форматов с bim_summary |

### Блокеры для первого тендера:

1. **Починить кодировку в bim_export.py** — 30 мин
2. **Починить _write_summary_sheet** — привести к формату bim_summary output — 1 час
3. **Подключить negative_keywords в _match_type_to_pattern** — 30 мин
4. **Отсортировать patterns по priority** — 15 мин

**Итого до тендера: ~2-3 часа работы.**

---

## 6. Топ-5 следующих шагов

### 1. Починить bim_export (P0, 2 часа)
- Перезаписать файл с корректной UTF-8 кодировкой
- Привести `_write_summary_sheet` к формату вывода `bim_summary`
- Исправить ключи: `bim_types` vs `bim_type`, `types` vs `type_count`
- Протестировать export для каждого из 5 типов данных

### 2. Активировать negative_keywords и priority (P0, 1 час)
- В `_match_type_to_pattern()` (bim_summary.py): добавить проверку negative_keywords
- Отсортировать patterns по priority DESC перед matching (или sort на этапе загрузки)
- В `_build_reverse_index()` (vor_vs_bim.py): при конфликте keywords выбирать pattern с высшим priority
- Проверить 4 конфликтных случая: марш, профиль, пб, лф

### 3. Устранить дублирование CAT_MAP (P1, 3 часа)
- Удалить ALL_CATEGORIES из bim_catalog.py, генерировать из CATEGORY_REGISTRY:
  ```python
  ALL_CATEGORIES = {k: (v['ost'], v['has_volume'], v['has_area'], v['has_length']) 
                    for k, v in CATEGORY_REGISTRY.items()}
  ```
- Удалить CAT_MAP_SEARCH из bim_search.py, CAT_MAP_INSPECT из bim_inspect.py — генерировать из CATEGORY_REGISTRY
- Для IronPython строк в bim_volumes/bim_report/bim_to_vor: генерировать CAT_MAP из CATEGORY_REGISTRY или переписать на _scan_engine

### 4. Вынести _load_patterns в _patterns.py (P1, 1 час)
- Создать `custom_tools/_patterns.py` с `_load_patterns()`, `PATTERNS_PATH`, `_match_type_to_pattern()`
- Исключить дублирование между vor_vs_bim.py и bim_summary.py
- Единая точка загрузки и matching паттернов

### 5. Сделать bim_query более robust (P2, 2 часа)
- Заменить default "Walls" на `{"error": "Could not determine category from query"}`
- Добавить стемминг для русских слов (хотя бы обрезка окончаний: "балок" → "балк", "стенах" → "стен")
- Добавить fallback через semantic patterns (если NL не распознал, попробовать patterns keywords)
- Документировать limitations

---

## Заключение

Проект значительно улучшился после рефакторинга. Ключевые достижения:

1. **Linked files** — теперь система может работать с реальными проектами, где 60-80% элементов в linked файлах
2. **Level grouping** — поэтажные объёмы для ВОР
3. **Семантический матчинг VOR↔BIM** — через patterns вместо имён категорий
4. **77 паттернов** — покрытие основных типов элементов
5. **Excel export** — путь к тендерной документации (нуждается в починке)

Основные оставшиеся проблемы — это "последняя миля": битая кодировка, мёртвый код (negative_keywords/priority), дублирование. Всё это исправимо за 1-2 дня.

**Система готова к первому реальному тендеру после починки bim_export и активации negative_keywords.** Это ~3 часа работы.
