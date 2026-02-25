# BIM-VOR MASTER PLAN
# Автоматическое заполнение ВОР объёмами из Revit
# Версия: 1.0 | Статус: ГОТОВ К СТАРТУ

---

## КОНТЕКСТ И ФАКТЫ (уже известны)

### Excel ВОР
- Путь: `C:\Users\kuklev.d.s\Downloads\тест\2025-12-16 _Разбивка стоимости работ (корр.5) _этап 1 (ПОС, коробка, кладка).xlsx`
- Лист: "ВОР (корр.5) Этап 1"
- 271 строк, 7 колонок
- col2 = Наименование работ
- col3 = Единица измерения
- col4 = Количество (заказчик)
- col5 = **КОЛИЧЕСТВО ГП ← сюда пишем**
- col6, col7 = прочее (не трогаем)

### Разметка строк
- **Заголовок раздела**: только col2 заполнен (col3 пуст)
- **Позиция (работа)**: col2 + col3 + col4 заполнены
- **Подзаголовок**: col2 + col3 заполнены, col4 пустой

### Три главных раздела
1. **Подготовительный период** — строки 5–54
2. **Подземная часть** — строки 55–210
3. **Надземная часть** — строки 211–271

### Инструменты агентов
- **Coordinator (я)**: MCP tools (bim_catalog, bim_volumes, bim_search, list_levels)
- **Субагенты**: exec + Read + Write + Edit (НЕТ MCP)
- **Revit из субагентов**: HTTP POST → `http://localhost:48884/revit_mcp/execute_code/`
- **Excel запись**: openpyxl (Python)
- **Полупрозрачность**: IronPython OverrideGraphicSettings в execute_revit_code

---

## ПРИНЦИПЫ РАБОТЫ

### 1. Coordinator никогда не падает
- Вся тяжёлая работа — в субагентах
- Coordinator только читает маленькие JSON файлы и спавнит агентов
- Максимум 5 tool calls на одно действие coordinator'а

### 2. Данные передаются через файлы
```
Агент → пишет result → файл → Coordinator читает → следующий агент
```

### 3. 10 попыток retry с эскалацией стратегии
```
Попытка 1-3  → стандартный поиск (первичная стратегия)
Попытка 4-6  → расширенный поиск (синонимы, больше категорий)
Попытка 7-9  → ультра-широкий поиск (все конструктивные элементы)
Попытка 10   → Opus reasoning финальная попытка
После 10     → пропуск с подробным логом
```

### 4. Выбор модели по задаче
| Задача | Модель | Причина |
|--------|--------|---------|
| Парсинг Excel | Sonnet | Механическая задача |
| Разделы с чёткими позициями (бетон, кладка) | Opus | Нужен точный reasoning для матчинга |
| Анализ падений агентов | Opus | Нужна диагностика |
| Запись в Excel + HTTP Revit | Sonnet | Исполнение |
| Первые 2 раздела (тест) | Opus | Высокая ставка первого раза |

Все агенты: `thinking: "high"` (ultrathink), `runTimeoutSeconds: 3000`

---

## ФАЗА 0: РАЗВЕДКА — ЗАВЕРШЕНА ✅

Результаты:
- `projects/bim-vor/vor_meta.json` — структура Excel ✅
- `projects/bim-vor/vor_preview.json` — строки 1-59 ✅
- `projects/bim-vor/vor_preview2.json` — строки 60-271 ✅
- Субагенты НЕ имеют MCP → используем HTTP POST ✅

---

## ФАЗА 1: ПАРСИНГ ВОР (Sonnet субагент)

### Задача агента
Читает весь Excel и создаёт JSON файлы для каждого подраздела.

### Входные данные агента
- Excel путь из `vor_meta.json`
- Правила разметки строк (заголовок/позиция/подзаголовок)

### Алгоритм парсинга
```python
sections = []
current_section = None
current_subsection = None

for row in rows:
    has_name = col2 is not None
    has_unit = col3 is not None
    has_qty  = col4 is not None and col4 != ""

    if has_name and not has_unit:
        # Заголовок раздела/подраздела
        current_section = new_section(col2, row_idx)
        sections.append(current_section)

    elif has_name and has_unit and not has_qty:
        # Подзаголовок (col3 есть, col4 нет)
        current_subsection = col2

    elif has_name and has_unit and has_qty:
        # ПОЗИЦИЯ — добавить в текущий раздел
        current_section.add_position({
            row_index: row_idx,        # для записи обратно в Excel
            name: col2,
            unit: col3,
            qty_client: col4,
            subsection: current_subsection,
            qty_gp_col: 5              # всегда col5
        })
```

### Выходные файлы
```
vor_sections/
├── section_index.json         ← список всех разделов с путями к файлам
├── section_01_pod_period.json ← Подготовительный период
├── section_02_kotlovan.json   ← Устройство котлована
├── section_03_fp_plita.json   ← Фундаментная плита
├── section_04_lent_fund.json  ← Ленточный фундамент
├── section_05_monolit_pod.json← Монолитные конструкции подземной части
├── section_06_monolit_nad.json← Монолитные конструкции надземной части
├── section_07_kladka.json     ← Кладка (наружные + внутренние)
└── section_08_metal.json      ← Металлоконструкции
```

### Формат section_XX.json
```json
{
  "section_id": "03",
  "section_name": "Фундаментная ж/б плита",
  "bim_relevance": "HIGH",
  "positions": [
    {
      "row_index": 84,
      "name": "Устройство бетонной подготовки фундаментной ж/б плиты из бетона В7,5 толщиной 100 мм",
      "unit": "м3",
      "qty_client": 295,
      "qty_gp_col": 5,
      "subsection": "Устройство бетонной подготовки",
      "status": "pending"
    }
  ]
}
```

### Флаг bim_relevance
Агент сам проставляет на основании юнитов и наименований:
- `HIGH` — м3/м2 конструктивные работы (бетон, кладка, перекрытия)
- `MEDIUM` — м3/м2 с неясным BIM-соответствием
- `LOW` — мп/шт конструктивные
- `SKIP` — тн/кг/компл/маш.час/мес (армирование, вес, временные)

---

## ФАЗА 2: BIM КАТАЛОГ (Coordinator через MCP)

### Что делает coordinator
```python
# Через MCP tool
result = bim_catalog()
# Сохраняет в bim_cache/catalog.json
```

### Формат catalog.json
```json
{
  "categories": [
    {
      "category": "OST_Walls",
      "display": "Стены",
      "types": [
        {"type_id": 12345, "name": "СУ10_Стена_Кирпич_250", "count": 48},
        {"type_id": 12346, "name": "Стена_Монолит_Бетон_200", "count": 23}
      ]
    },
    {
      "category": "OST_Floors",
      "display": "Перекрытия",
      "types": [...]
    }
  ]
}
```

Этот файл агент читает чтобы понять что вообще есть в модели.

---

## ФАЗА 3: ЦИКЛ ПО РАЗДЕЛАМ

### Логика выбора что искать (КЛЮЧЕВАЯ ЧАСТЬ)

#### Таблица матчинга ВОР → Revit

| ВОР ключевые слова | Ед.изм | Revit категория | Параметр | Конверсия |
|--------------------|--------|-----------------|----------|-----------|
| "стен" + "бетон" | м3 | OST_Walls | HOST_VOLUME_COMPUTED | × 0.028317 |
| "стен" + "кирпич" + "кладка" | м3 | OST_Walls | HOST_VOLUME_COMPUTED | × 0.028317 |
| "стен" + "кирпич/пеноблок" | м2 | OST_Walls | HOST_AREA_COMPUTED | × 0.092903 |
| "колонн" | м3 | OST_StructuralColumns | Volume | × 0.028317 |
| "перекрыти" + "плит" | м3 | OST_Floors | Volume | × 0.028317 |
| "перекрыти" + "плит" | м2 | OST_Floors | Area | × 0.092903 |
| "балк" | м3 | OST_StructuralFraming | Volume | × 0.028317 |
| "лестнич" + "марш" | м3 | OST_Stairs, OST_Floors | Volume | × 0.028317 |
| "лестнич" + "площадк" | м3 | OST_Floors | Volume | × 0.028317 |
| "фундаментн" + "плит" | м3 | OST_StructuralFoundation, OST_Floors | Volume | × 0.028317 |
| "перегородок" + 120мм | м2 | OST_Walls (толщ~120мм) | Area | × 0.092903 |
| "перегородок" + 250мм | м3 | OST_Walls (толщ~250мм) | Volume | × 0.028317 |
| "планировка территории" | м2 | → SKIP (нет в BIM) | - | - |
| "армирован" | тн | → SKIP | - | - |
| "гидроизоляц" | м2 | → SKIP | - | - |
| "бетонн. подготовк" | м3 | → попытаться OST_Floors (thin) | Volume | × 0.028317 |
| компл/маш.час/мес | любые | → SKIP | - | - |

#### Алгоритм фильтрации элементов в IronPython

```python
# Агент формирует этот код и отправляет через HTTP
code = """
import clr
clr.AddReference('RevitAPI')
from Autodesk.Revit import DB

# STEP 1: Собрать кандидатов по категории
collector = DB.FilteredElementCollector(doc)
elements = (collector
    .OfCategory(DB.BuiltInCategory.OST_Walls)
    .WhereElementIsNotElementType()
    .ToElements())

# STEP 2: Фильтр по ключевым словам из названия типа
keywords = [u"кирпич", u"КСО", u"М150"]  # из ВОР позиции
thickness_mm = 250  # из ВОР позиции

results = []
for el in elements:
    # Получаем имя типа
    type_name_param = el.get_Parameter(
        DB.BuiltInParameter.SYMBOL_NAME_PARAM)
    if not type_name_param:
        continue
    type_name = type_name_param.AsString() or ""

    # Получаем толщину (для стен)
    width_param = el.get_Parameter(DB.BuiltInParameter.WALL_ATTR_WIDTH_PARAM)
    width_mm = round(width_param.AsDouble() * 304.8) if width_param else 0

    # Фильтруем: ключевые слова OR толщина
    name_lower = type_name.lower()
    keyword_match = any(kw.lower() in name_lower for kw in keywords)
    thickness_match = abs(width_mm - thickness_mm) < 15  # допуск 15мм

    if keyword_match or thickness_match:
        area_p = el.get_Parameter(DB.BuiltInParameter.HOST_AREA_COMPUTED)
        vol_p = el.get_Parameter(DB.BuiltInParameter.HOST_VOLUME_COMPUTED)
        results.append({
            "id": el.Id.IntegerValue,
            "type": type_name,
            "width_mm": width_mm,
            "area_sqft": area_p.AsDouble() if area_p else 0,
            "vol_cuft": vol_p.AsDouble() if vol_p else 0,
        })

output(results)
"""
```

#### Стратегии поиска по попыткам

**Попытка 1**: точный матч по ключевым словам + толщина из наименования
**Попытка 2**: только ключевые слова (без толщины)
**Попытка 3**: только категория + единица измерения (все стены → агрегация)
**Попытка 4**: добавляем смежные категории (OST_Walls + OST_StructuralWalls)
**Попытка 5**: поиск без фильтра имени типа (все элементы категории)
**Попытка 6**: альтернативная категория (если стены не нашли → может StructuralFraming?)
**Попытка 7**: полный scan всех конструктивных категорий
**Попытка 8**: поиск по параметру материала (не типа)
**Попытка 9**: поиск без учёта связанных файлов (только host model)
**Попытка 10**: Opus reasoning → анализ почему не нашли → финальный запрос

#### Что считать успехом
- Нашли элементы с ненулевым объёмом/площадью
- Объём имеет смысл: не ноль, не космически большой (проверка: ratio к qty_client должен быть 0.5–2.0)

---

## ФАЗА 3: ДЕТАЛЬНАЯ РАБОТА SECTION EXPERT АГЕНТА

### Структура работы агента (псевдокод)

```
SECTION EXPERT START:
  1. Читает section_XX.json
  2. Читает bim_cache/catalog.json
  3. Создаёт results/section_XX_progress.json (пустой, для recovery)
  4. Для каждой позиции (pos) в section:
     a. Если pos.status == "done" → SKIP (recovery после падения)
     b. Если pos.unit в ["тн","кг","компл","маш/час","маш.час","мес","компл."] → 
        → пометить NOT_IN_BIM, следующая позиция
     c. Вызов FIND_IN_BIM(pos) → {volume, element_ids, strategy_used}
     d. Если найдено:
        - WRITE_TO_EXCEL(pos.row_index, volume)
        - COLORIZE_ELEMENTS(element_ids)
        - Обновить progress.json: pos.status = "done", pos.volume_found = volume
     e. Если не найдено (все 10 попыток):
        - Обновить progress.json: pos.status = "not_found"
        - Лог: почему не нашли
  5. Сохранить results/section_XX_done.json
  6. Обновить PROGRESS.md: [x] section_XX
```

### Функция FIND_IN_BIM(pos) — сердце системы

```python
def find_in_bim(pos, attempt=1):
    strategy = get_strategy(pos, attempt)
    # strategy содержит: categories, keywords, filter_by_thickness, min_width, max_width

    irpy_code = build_ironpython_query(strategy)
    result = http_post_to_revit(irpy_code)

    if result['status'] == 'error':
        return None, attempt < 10 ? find_in_bim(pos, attempt+1) : None

    elements = result['data']
    if len(elements) == 0:
        return find_in_bim(pos, attempt+1) if attempt < 10 else (None, [])

    # Агрегируем объём
    if pos['unit'] == 'м3':
        volume = sum(e['vol_cuft'] for e in elements) * 0.028317
    elif pos['unit'] == 'м2':
        volume = sum(e['area_sqft'] for e in elements) * 0.092903
    elif pos['unit'] == 'шт':
        volume = len(elements)

    # Sanity check: сравниваем с qty_client
    if pos['qty_client']:
        ratio = volume / pos['qty_client']
        if ratio < 0.1 or ratio > 10:
            # Подозрительно — попробуем ещё
            log(f"Sanity check fail: got {volume}, expected ~{pos['qty_client']}, ratio={ratio}")
            return find_in_bim(pos, attempt+1) if attempt < 10 else (volume, element_ids)

    element_ids = [e['id'] for e in elements]
    return volume, element_ids
```

### Функция HTTP POST к Revit

```python
def http_post_to_revit(code):
    import urllib.request, json, urllib.error

    payload = json.dumps({"code": code}).encode("utf-8")
    req = urllib.request.Request(
        "http://localhost:48884/revit_mcp/execute_code/",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"status": "error", "message": str(e)}
    except Exception as e:
        return {"status": "error", "message": str(e)}
```

### Функция WRITE_TO_EXCEL

**РЕЖИМ 1 (текущий): openpyxl на тестовой копии**
```python
def write_to_excel(row_index, volume):
    from openpyxl import load_workbook
    # ТЕСТ: копия файла, не трогаем оригинал
    excel_path = r"C:\Users\kuklev.d.s\clawd\projects\bim-vor\TEST_VOR.xlsx"
    wb = load_workbook(excel_path)
    ws = wb.active
    ws.cell(row=row_index, column=5).value = round(volume, 2)
    wb.save(excel_path)
    wb.close()
```

**РЕЖИМ 2 (после валидации): COM на живом открытом Excel**
```python
def write_to_excel_live(row_index, volume):
    import win32com.client
    xl = win32com.client.GetActiveObject("Excel.Application")
    for wb in xl.Workbooks:
        if "2025-12-16" in wb.Name:
            wb.ActiveSheet.Cells(row_index, 5).Value = round(volume, 2)
            return
```

⚠️ **ВАЖНО (openpyxl режим)**: открыть → записать → закрыть на каждой позиции.
Не держать wb открытым весь раздел — потеряем данные при падении.

**Переключение на COM**: после того как весь ВОР отработан на тесте и результаты
проверены вручную → запускаем заново с РЕЖИМ 2 на оригинальном файле.

### Функция COLORIZE_ELEMENTS (полупрозрачность в Revit)

```python
def colorize_elements(element_ids):
    code_template = """
import clr
clr.AddReference('RevitAPI')
from Autodesk.Revit import DB

element_ids = {element_ids}

view = doc.ActiveView
ogs = DB.OverrideGraphicSettings()
ogs.SetSurfaceTransparency(70)

t = DB.Transaction(doc, "BIM-VOR: set transparency")
t.Start()
try:
    count = 0
    for eid_int in element_ids:
        eid = DB.ElementId(eid_int)
        view.SetElementOverrides(eid, ogs)
        count += 1
    t.Commit()
    output({{"status": "ok", "count": count}})
except Exception as e:
    t.RollBack()
    output({{"status": "error", "message": str(e)}})
""".format(element_ids=str(element_ids))

    return http_post_to_revit(code_template)
```

---

## УПРАВЛЕНИЕ ПАДЕНИЯМИ АГЕНТОВ

### Как coordinator следит за агентами

```python
# После spawn:
child_key = "agent:main:subagent:XXXXXXXX"

# При каждом heartbeat (я автоматически проверяю):
sessions_list(activeMinutes=120, messageLimit=1)

# Если агент упал (abortedLastRun: true):
#   1. Читаю logs/section_XX_attempt_N.log
#   2. Читаю results/section_XX_progress.json (последний чекпоинт)
#   3. Определяю причину падения
#   4. Корректирую задание
#   5. Spawn нового агента с инструкцией "продолжай с позиции X"
```

### Причины падений и решения

| Причина | Симптомы | Решение |
|---------|---------|---------|
| HTTP timeout Revit | urllib.error.URLError timeout | Уменьшить timeout=60→30, добавить retry |
| Revit занят | HTTP 500 | Пауза 5 сек, повтор |
| JSON parse error | SyntaxError в коде IronPython | Упростить код, escape кириллицы |
| Excel заблокирован | PermissionError при wb.save() | Закрыть Excel, повтор |
| Контекст агента переполнен | abortedLastRun | Разбить раздел на подразделы |
| IronPython ошибка | AttributeError в code | Исправить код шаблона |
| Нет элементов | 0 результатов | Расширить стратегию поиска |

### Recovery prompt для агента после падения

```
Продолжи заполнение раздела {section_name}.
Файл прогресса: projects/bim-vor/results/section_XX_progress.json
Пропусти все позиции со статусом "done".
Начни с первой позиции со статусом "pending".
Причина предыдущего падения: {reason}
Исправление: {fix}
```

---

## КОДОВЫЕ ШАБЛОНЫ ДЛЯ АГЕНТОВ

### Шаблон поиска стен

```python
WALL_SEARCH_CODE = """
import clr, json
clr.AddReference('RevitAPI')
from Autodesk.Revit import DB

keywords = {keywords}
min_width_mm = {min_width}
max_width_mm = {max_width}

collector = DB.FilteredElementCollector(doc)
elements = (collector.OfCategory(DB.BuiltInCategory.OST_Walls)
    .WhereElementIsNotElementType().ToElements())

results = []
for el in elements:
    type_p = el.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)
    type_name = type_p.AsString() if type_p else ""
    
    width_p = el.get_Parameter(DB.BuiltInParameter.WALL_ATTR_WIDTH_PARAM)
    width_mm = round(width_p.AsDouble() * 304.8) if width_p else 0
    
    area_p = el.get_Parameter(DB.BuiltInParameter.HOST_AREA_COMPUTED)
    vol_p = el.get_Parameter(DB.BuiltInParameter.HOST_VOLUME_COMPUTED)
    
    kw_match = any(kw.lower() in type_name.lower() for kw in keywords) if keywords else True
    width_match = (min_width_mm <= width_mm <= max_width_mm) if min_width_mm > 0 else True
    
    if kw_match and width_match:
        results.append({
            "id": el.Id.IntegerValue,
            "type": type_name,
            "width_mm": width_mm,
            "area_sqft": area_p.AsDouble() if area_p else 0,
            "vol_cuft": vol_p.AsDouble() if vol_p else 0
        })

output(results)
"""
```

### Шаблон поиска перекрытий

```python
FLOOR_SEARCH_CODE = """
import clr
clr.AddReference('RevitAPI')
from Autodesk.Revit import DB

keywords = {keywords}
min_thick_mm = {min_thick}
max_thick_mm = {max_thick}

collector = DB.FilteredElementCollector(doc)
elements = (collector.OfCategory(DB.BuiltInCategory.OST_Floors)
    .WhereElementIsNotElementType().ToElements())

results = []
for el in elements:
    type_p = el.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)
    type_name = type_p.AsString() if type_p else ""
    
    thick_p = el.get_Parameter(DB.BuiltInParameter.FLOOR_ATTR_THICKNESS_PARAM)
    thick_mm = round(thick_p.AsDouble() * 304.8) if thick_p else 0
    
    area_p = el.LookupParameter("Area")
    vol_p = el.LookupParameter("Volume")
    
    kw_match = any(kw.lower() in type_name.lower() for kw in keywords) if keywords else True
    thick_match = (min_thick_mm <= thick_mm <= max_thick_mm) if min_thick_mm > 0 else True
    
    if kw_match and thick_match:
        results.append({
            "id": el.Id.IntegerValue,
            "type": type_name,
            "thick_mm": thick_mm,
            "area_sqft": area_p.AsDouble() if area_p else 0,
            "vol_cuft": vol_p.AsDouble() if vol_p else 0
        })

output(results)
"""
```

### Шаблон поиска колонн

```python
COLUMN_SEARCH_CODE = """
import clr
clr.AddReference('RevitAPI')
from Autodesk.Revit import DB

keywords = {keywords}

results = []
for cat in [DB.BuiltInCategory.OST_StructuralColumns, DB.BuiltInCategory.OST_Columns]:
    collector = DB.FilteredElementCollector(doc)
    elements = (collector.OfCategory(cat)
        .WhereElementIsNotElementType().ToElements())
    
    for el in elements:
        type_p = el.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)
        type_name = type_p.AsString() if type_p else ""
        
        vol_p = el.LookupParameter("Volume")
        
        kw_match = any(kw.lower() in type_name.lower() for kw in keywords) if keywords else True
        if kw_match:
            results.append({
                "id": el.Id.IntegerValue,
                "type": type_name,
                "vol_cuft": vol_p.AsDouble() if vol_p else 0
            })

output(results)
"""
```

---

## ФАЙЛОВАЯ СТРУКТУРА (полная)

```
projects/bim-vor/
├── MASTER_PLAN.md            ← этот файл
├── PROGRESS.md               ← трекер статусов
├── vor_meta.json             ← структура Excel ✅
├── vor_preview.json          ← строки 1-59 ✅
├── vor_preview2.json         ← строки 60-271 ✅
│
├── vor_sections/
│   ├── section_index.json    ← список всех разделов
│   ├── section_01_pod_period.json
│   ├── section_02_kotlovan.json
│   ├── section_03_fp_plita.json
│   ├── section_04_lent_fund.json
│   ├── section_05_monolit_pod.json
│   ├── section_06_monolit_nad.json
│   ├── section_07_kladka.json
│   └── section_08_metal.json
│
├── bim_cache/
│   ├── catalog.json          ← все типы Revit (от MCP)
│   └── levels.json
│
├── results/
│   ├── section_01_progress.json   ← live прогресс (recovery)
│   ├── section_01_done.json       ← финальный результат раздела
│   └── FINAL_REPORT.md
│
├── logs/
│   ├── section_01_attempt_1.log
│   ├── section_01_attempt_2.log   ← если был retry
│   └── ...
│
└── agent_prompts/
    ├── parser_agent_task.md       ← task для Phase 1 агента
    └── section_expert_task.md     ← шаблон task для Phase 3 агентов
```

---

## СЕКЦИЯ О ЧЁМ АГЕНТ ДОЛЖЕН ПОМНИТЬ ВСЕГДА

### Обязательные правила для каждого Section Expert агента:

1. **Писать прогресс в файл ПОСЛЕ КАЖДОЙ позиции** (не после раздела)
2. **Excel: открыть → записать → закрыть** (не держать открытым)
3. **Кириллицу в IronPython** — только через unicode escape `u"\\u043a\\u0438\\u0440\\u043f\\u0438\\u0447"` или через bytes, не через литералы
4. **При HTTP ошибке** — подождать 3 сек, повторить (не падать сразу)
5. **При нулевых элементах** — расширить стратегию, не пропускать
6. **Sanity check** — если нашли объём в 10× больше ожидаемого → это ошибка, искать дальше
7. **Логировать каждую попытку** в logs/section_XX_attempt_N.log

---

## ОЖИДАЕМЫЕ РЕЗУЛЬТАТЫ ПО РАЗДЕЛАМ

### Раздел 1: Подготовительный период (строки 5-54)
- **BIM relevance**: ОЧЕНЬ НИЗКАЯ (~95% позиций — НЕ_В_БИМ)
- Компл, шт, мп, маш.час, мес — всё вне BIM
- Возможно: Механизированная планировка территории (м2) → может быть Topography
- Стратегия: быстро проходим, почти всё пропускаем
- Модель: Sonnet (нет смысла тратить Opus на SKIP-раздел)

### Раздел 2: Подземная часть (строки 55-210)
- **BIM relevance**: СРЕДНЯЯ (~40% позиций)
- Что есть в BIM: бетонирование стен/колонн/плит/лестниц, кладка перегородок
- Что не в BIM: армирование (тн), гидроизоляция (м2 покрытий), временные конструкции
- Модель: Opus (сложный матчинг)

### Раздел 3: Надземная часть (строки 211-271)
- **BIM relevance**: ВЫСОКАЯ (~55% позиций)
- Что есть в BIM: стены (бетон + кладка), колонны, перекрытия, балки, лестницы
- Что не в BIM: армирование (тн), металлоконструкции (тн), гидроизоляция
- Модель: Opus (наиболее важный раздел)

---

## ПЛАН ЗАПУСКА

### Немедленно: Фаза 2 (BIM каталог через MCP)
Coordinator делает сам — 1 tool call.

### Затем: Фаза 1 (Парсер ВОР)
Spawn Sonnet агента с task из agent_prompts/parser_agent_task.md

### Затем: Фаза 3 начиная с раздела 1
- Spawn Section Expert (Sonnet для раздела 1, Opus для 2 и 3)
- Мониторинг каждые ~10 мин
- Recovery по PROGRESS.md и progress.json

### Критерии успеха
- [ ] Excel col5 заполнена для всех BIM-matchable позиций
- [ ] Полупрозрачные элементы в Revit 3D виде
- [ ] results/FINAL_REPORT.md с итогами
- [ ] skills/bim-vor/SKILL.md зафиксирован

---

## СТОП-СИГНАЛЫ (эскалировать Господину)

- Revit не отвечает более 5 мин подряд
- Excel файл заблокирован (открыт другим процессом)
- Все 10 попыток провалились для 3+ разделов подряд
- Агент заполнил данные явно неверные (объёмы в 100× от ожидаемого)
- Ошибка авторизации GitHub при auto-commit
