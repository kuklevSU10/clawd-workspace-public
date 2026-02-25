# NAVISWORKS_MASTER_PLAN.md

**Дата:** 2026-02-24
**Автор:** Claude Opus (архитектор-стратег)
**Версия:** 1.0
**Основание:** REVIEW_NAVISWORKS.md + NAVISWORKS_PLAN.md + Revit MCP etalon (18 tools)

---

## Цель и контекст

### Проблема
Заказчик присылает **только NWD файл** — без Revit модели.
Нужно выполнить полный тендерный анализ (каталог, объёмы, ВОР) имея только Navisworks Manage.

### Решение
Создать Navisworks MCP — набор Python MCP tools, которые общаются с C# плагином
в Navisworks через HTTP (порт 48885), аналогично существующему Revit MCP (порт 48884).

### Ключевое техническое открытие
При экспорте Revit → NWC **все Revit-параметры сохраняются** в PropertyCategories:
- `"Element"` → Category, Family, Type, Id
- `"Revit Type Parameters"` → Width, Function, материалы
- `"Revit Element Parameters"` → Level, Volume, Area, Length (в футах!)
- `"LcOaNode"` → отображаемое имя в дереве

**Это означает:** для моделей из Revit нам НЕ нужен Quantify/Takeoff API.
Мы читаем точные объёмы/площади из сохранённых Revit-параметров.
BBox fallback — только для non-Revit моделей (IFC, AutoCAD, ArchiCAD).

### Принципиальное отличие от Revit MCP
| Аспект | Revit MCP | Navisworks MCP |
|--------|-----------|----------------|
| Код выполнения | IronPython динамически | C# предкомпилированный |
| Порт | 48884 | 48885 |
| API | Revit API (DB namespace) | Navisworks API (ModelItem tree) |
| Объёмы | BuiltInParameter напрямую | PropertyCategories (Revit params) |
| Новая фича | Генерируем IronPython код | Компилируем новый C# route |

**Следствие:** каждая новая возможность требует нового C# route в DLL,
перекомпиляции и деплоя. Поэтому C# route должен быть максимально
универсальным (параметризованные запросы, а не один route на запрос).


---

## Архитектура решения

```
                         +------------------+
                         |   Claude / AI    |
                         +--------+---------+
                                  |
                           MCP Protocol
                                  |
                    +-------------+-------------+
                    |                           |
          +---------+---------+     +-----------+-----------+
          |  Revit MCP Server |     | Navisworks MCP Server |
          |  (CPython, :8000) |     | (CPython, :8000)      |
          +---------+---------+     +-----------+-----------+
                    |                           |
              HTTP :48884                 HTTP :48885
                    |                           |
          +---------+---------+     +-----------+-----------+
          | pyRevit Routes    |     | NW Routes (C# Plugin) |
          | (IronPython)      |     | (.NET 4.8, HttpListener)|
          +---------+---------+     +-----------+-----------+
                    |                           |
          +---------+---------+     +-----------+-----------+
          |   Revit API       |     | Navisworks API        |
          |   (DB namespace)  |     | (ModelItem, PropCats) |
          +-------------------+     +-----------------------+
```

### Компоненты

**1. C# Plugin (NavisworksRoutes.dll)**
- Загружается при старте Navisworks через PackageContents.xml
- HttpListener на порту 48885 (background thread)
- Маршруты: /status, /catalog, /volumes, /inspect, /search, /levels, /model_info, /export
- Каждый маршрут — статический метод, принимает HttpListenerRequest, возвращает object → JSON

**2. Python MCP Tools (navisworks_*.py)**
- HTTP клиент (_navisworks_client.py) → вызовы к localhost:48885
- Каждый Python tool = async wrapper над HTTP вызовом
- Регистрация через register_navisworks_*_tools(mcp_server)
- Graceful degradation: если NW не запущен → понятная ошибка на русском

**3. NavisworksBatch (console app)**
- Отдельный .exe для headless операций (без GUI Navisworks)
- Использует NavisworksApplication (Automation API)
- Задачи: агрегация NWC→NWD, export
- Вызывается из Python через subprocess

### Порты и не-конфликты
| Сервис | Порт | Статус |
|--------|------|--------|
| Revit pyRevit Routes | 48884 | Занят (не трогаем) |
| **Navisworks Routes** | **48885** | **Наш** |
| MCP Server | 8000 | Общий сервер |


---

## Таблица соответствия: Revit MCP <> Navisworks MCP

| # | Revit MCP Tool | Navisworks MCP Tool | Фаза | Метод получения данных |
|---|---------------|---------------------|------|----------------------|
| 1 | `bim_catalog` | `nw_catalog` | 1 | ModelItem tree → группировка по Category из PropertyCategories |
| 2 | `bim_volumes` | `nw_volumes` | 1 | PropertyCategories → "Volume"/"Area" (Revit params) + BBox fallback |
| 3 | `model_info` | `nw_model_info` | 1 | Document.FileName, Units, Models count, grid/level info |
| 4 | `list_levels` | `nw_levels` | 1 | Поиск по PropertyCategories → "Level" parameter |
| 5 | `bim_inspect` | `nw_inspect` | 2 | Все PropertyCategories элемента по ElementId / DisplayName |
| 6 | `bim_search` | `nw_search` | 2 | Navisworks Search API (SearchCondition) или ручной обход |
| 7 | `bim_summary` | `nw_summary` | 2 | Агрегация catalog + volumes + levels |
| 8 | `bim_export_excel` | `nw_export_excel` | 3 | Python openpyxl на основе данных из nw_catalog/nw_volumes |
| 9 | `bim_vor_generate` | `nw_vor_generate` | 3 | Адаптация bim_vor_generate + global_patterns.json |
| 10 | `vor_vs_bim` | `vor_vs_nw` | 3 | Адаптация vor_vs_bim для NW данных |
| 11 | `execute_revit_code` | `nw_execute_query` | 4 | Параметризованный C# route (не произвольный код!) |
| 12 | `colorize_elements` | `nw_colorize` | 4 | Navisworks Override Appearance API |
| 13 | `bim_audit` | `nw_audit` | 4 | Проверка: пустые параметры, дубли, нулевые объёмы |
| 14 | `bim_report` | `nw_report` | 3 | Сводный отчёт (catalog + volumes + levels в Markdown) |
| 15 | `bim_links` | — | — | Не применимо (NWD уже агрегирован) |
| 16 | `list_linked_files` | `nw_list_models` | 1 | Document.Models → список NWC внутри NWD |
| 17 | `bim_catalog_linked` | — | — | Не нужно (все модели в одном NWD) |
| 18 | `bim_query` | `nw_query` | 2 | Универсальный запрос по PropertyCategories |

### Инструменты, которых НЕТ в Revit MCP, но нужны для Navisworks
| Tool | Описание | Фаза |
|------|----------|------|
| `nw_aggregate` | Объединение NWC файлов в один NWD | 0 |
| `nw_detect_source` | Определение источника модели (Revit/IFC/AutoCAD) | 1 |
| `nw_property_categories` | Список всех PropertyCategories в модели (для диагностики) | 2 |


---

## Технические решения

### Решение 1: Revit-параметры vs Quantify API

**Выбор:** Читать объёмы из PropertyCategories ("Revit Element Parameters" → Volume/Area).

**Почему:**
- Takeoff/Quantify API не имеет публичного data API (подтверждено в REVIEW)
- Для NWC из Revit: точные Revit-значения уже есть в PropertyCategories
- BBox fallback для non-Revit моделей даёт приемлемую приближённость

**Альтернатива отвергнута:** Quantify GUI-based extraction (требует ручной настройки).

**Fallback стратегия:**
1. Ищем "Revit Element Parameters" → "Volume" → точное значение (конвертируем ft3→m3)
2. Если не найдено → BBox approximation
3. Если BBox пуст → volume = 0, помечаем флагом "no_geometry"

### Решение 2: Один универсальный C# route vs много специализированных

**Выбор:** Гибрид. 4-5 специализированных routes + 1 параметризованный query route.

**Почему:**
- Каждая перекомпиляция = деплой + перезапуск NW (дорого)
- Параметризованный /query route принимает: что собирать, как фильтровать, как группировать
- Специализированные routes для критически важных операций (catalog, volumes)

**Параметризованный /query route (C#):**
```
POST /query
{
  "collect": ["category", "type", "level", "volume", "area"],
  "filter": {"category": "Walls", "level": "01 Этаж"},
  "group_by": "type",
  "limit": 500
}
```
Один C# метод обходит ModelItem tree, собирает запрошенные свойства,
фильтрует и группирует. Это "mini-query-engine" для Navisworks.

### Решение 3: Порт 48885

**Выбор:** 48885 (уже реализовано в текущем коде).

**Почему:** 48884 занят Revit Routes. 48885 = следующий номер. Оба могут работать одновременно.

### Решение 4: Определение источника модели (Source Detection)

**Выбор:** Автоматическое определение через PropertyCategories.

**Логика:**
- Если есть категория "Revit Type Parameters" → источник = Revit
- Если есть категория "IFC" / "IfcPropertySet" → источник = IFC
- Если есть категория "AutoCAD" / "DWG" → источник = AutoCAD
- Иначе → источник = "Unknown"

**Почему важно:** Стратегия извлечения данных зависит от источника.
Для Revit — PropertyCategories. Для IFC — IfcPropertySets. Для AutoCAD — BBox only.

### Решение 5: Конвертация единиц

**Выбор:** Определять единицы модели через Document.Units + автоконвертация.

**Факт:** Revit-параметры в NWC хранятся в единицах Revit (футы).
```csharp
// В C# route: конвертация из внутренних единиц
double toMeters;
switch (doc.Units)
{
    case Units.Feet: toMeters = 0.3048; break;
    case Units.Meters: toMeters = 1.0; break;
    case Units.Millimeters: toMeters = 0.001; break;
    default: toMeters = 1.0; break;
}
// Revit parameters: ALWAYS in feet regardless of doc.Units
double volumeM3 = revitVolumeParam * 0.028316846592; // ft3 -> m3
double areaM2 = revitAreaParam * 0.09290304;          // ft2 -> m2
```

### Решение 6: nw_execute_query вместо execute_code

**Выбор:** НЕ делаем аналог execute_revit_code (произвольный код).

**Почему:** Navisworks plugin — компилированный C#. Нет IronPython REPL.
Динамическая компиляция C# через Roslyn возможна, но:
- Риски безопасности
- Сложность (CSharpScript.EvaluateAsync)
- Первая версия должна быть простой

**Вместо этого:** /query route с параметрами покрывает 95% случаев.
execute_code оставляем для Phase 4 (если понадобится).


---

## Фазы разработки

### Фаза 0: Подготовка и P0 fixes (2 часа)

**Цель:** Компилируемый, деплоящийся плагин с работающим /status.

**Deliverables:**
- [x] P0.1 HasGeometry (уже исправлено в текущем коде)
- [x] P0.2-P0.3 Takeoff API (уже заменено на NotSupportedException → BBox fallback)
- [ ] P0.5: Переименовать navisworks_routes.addin → PackageContents.xml
- [ ] Удалить ClashRoute.cs полностью (не нужен для тендерной расценки)
- [ ] Удалить navisworks_clash.py
- [ ] Обновить RoutesServer.cs: убрать clash routes из dispatch
- [ ] Добавить P2.1 fix: Server.Stop() → Close() + Join()
- [ ] Добавить файловый лог в %TEMP%\NavisworksRoutes.log

**C# изменения:**
| Файл | Действие |
|------|---------|
| navisworks_routes.addin | Переименовать → PackageContents.xml |
| Routes/ClashRoute.cs | УДАЛИТЬ |
| RoutesServer.cs | Убрать 2 строки маршрутов clash, добавить Close()/Join() в Stop() |
| Plugin.cs | Без изменений |
| NavisworksRoutes.csproj | Убрать ClashRoute.cs из Include |

**Python изменения:**
| Файл | Действие |
|------|---------|
| navisworks_clash.py | УДАЛИТЬ |
| navisworks_volumes.py | Убрать try/except для Python 2 (P2.2) |

**Риски:**
- Компиляция — нужен Visual Studio с Navisworks SDK references
- Наличие Navisworks DLLs на машине

**Критерии завершения:**
1. `dotnet build` / VS Build → 0 errors
2. Плагин деплоится в ApplicationPlugins
3. `curl http://localhost:48885/status` → JSON с version, file, elements

**Пересмотреть план после этой фазы:**
- Если Navisworks DLLs недоступны → нужен другой подход
- Если порт 48885 конфликтует → выбрать другой порт


### Фаза 1: Ядро — catalog, volumes, model_info, levels (4-5 часов)

**Цель:** Получить из NWD те же данные что bim_catalog и bim_volumes дают из Revit.

**Deliverables:**
- C# route: GET /catalog → список категорий с типами и количеством
- C# route: GET /volumes?category=Walls&group_by=type → объёмы по типам
- C# route: GET /model_info → мета-информация о модели
- C# route: GET /levels → список уровней
- C# route: GET /models → список NWC файлов в NWD
- C# route: GET /detect_source → Revit/IFC/AutoCAD
- Python: nw_catalog, nw_volumes, nw_model_info, nw_levels, nw_list_models, nw_detect_source

**C# изменения (новые файлы):**
| Файл | Описание |
|------|---------|
| Routes/CatalogRoute.cs | Обход ModelItem tree, группировка по Category→Type |
| Routes/VolumesRoute.cs | Замена текущего QuantifyRoute — чтение Revit params из PropertyCategories |
| Routes/ModelInfoRoute.cs | FileName, Units, Models.Count, source detection |
| Routes/LevelsRoute.cs | Сбор уникальных Level из PropertyCategories |
| Helpers/PropertyHelper.cs | Утилиты: GetRevitParam(), GetCategory(), ConvertUnits() |

**Ключевой C# код — PropertyHelper.cs:**
```csharp
public static class PropertyHelper
{
    // Категории свойств в NWC из Revit
    private static readonly string[] REVIT_ELEMENT_CATS = {
        "Revit Element Parameters",      // en
        "Параметры элемента Revit",      // ru
        "Element"                         // fallback
    };
    private static readonly string[] REVIT_TYPE_CATS = {
        "Revit Type Parameters",
        "Параметры типа Revit"
    };

    public static string GetRevitParam(ModelItem item, string paramName)
    {
        foreach (PropertyCategory cat in item.PropertyCategories)
        {
            string catName = cat.DisplayName ?? "";
            bool isRevitCat = false;
            foreach (var rc in REVIT_ELEMENT_CATS)
                if (catName.Equals(rc, StringComparison.OrdinalIgnoreCase))
                    { isRevitCat = true; break; }
            foreach (var rc in REVIT_TYPE_CATS)
                if (catName.Equals(rc, StringComparison.OrdinalIgnoreCase))
                    { isRevitCat = true; break; }

            if (!isRevitCat) continue;

            foreach (DataProperty prop in cat.Properties)
            {
                if ((prop.DisplayName ?? "").Equals(paramName, StringComparison.OrdinalIgnoreCase))
                    return prop.Value.ToDisplayString();
            }
        }
        return null;
    }

    public static double GetRevitDouble(ModelItem item, string paramName)
    {
        string val = GetRevitParam(item, paramName);
        if (val == null) return 0.0;
        double result;
        if (double.TryParse(val, System.Globalization.NumberStyles.Float,
            System.Globalization.CultureInfo.InvariantCulture, out result))
            return result;
        return 0.0;
    }

    public static string GetCategory(ModelItem item)
    {
        // 1. Ищем в "Element" → "Category"
        string cat = GetPropertyFromCategory(item, "Element", "Category");
        if (cat != null) return cat;
        // Русский вариант
        cat = GetPropertyFromCategory(item, "Элемент", "Категория");
        if (cat != null) return cat;
        // 2. Fallback: Parent.DisplayName
        if (item.Parent != null) return item.Parent.DisplayName ?? "Unknown";
        return item.DisplayName ?? "Unknown";
    }

    public static string DetectSource(Document doc)
    {
        // Проверяем первый элемент с геометрией
        foreach (Model model in doc.Models)
        {
            var item = FindFirstGeometry(model.RootItem);
            if (item == null) continue;
            foreach (PropertyCategory cat in item.PropertyCategories)
            {
                string name = cat.DisplayName ?? "";
                if (name.Contains("Revit")) return "Revit";
                if (name.Contains("IFC") || name.Contains("Ifc")) return "IFC";
                if (name.Contains("AutoCAD") || name.Contains("DWG")) return "AutoCAD";
                if (name.Contains("ArchiCAD")) return "ArchiCAD";
            }
        }
        return "Unknown";
    }
}
```

**Python изменения (новые файлы):**
| Файл | Описание |
|------|---------|
| navisworks_catalog.py | nw_catalog(categories=None) → {Category: {types, counts}} |
| navisworks_model_info.py | nw_model_info() → {file, units, source, models_count} |
| navisworks_levels.py | nw_levels() → ["01 Этаж", "02 Этаж", ...] |

**Изменения в существующих файлах:**
| Файл | Изменение |
|------|-----------|
| navisworks_volumes.py | Переписать: использовать новый /volumes route |
| _navisworks_client.py | Добавить async helpers |
| main.py | Зарегистрировать новые tools |

**Риски:**
- Разные языковые версии NW → PropertyCategories на русском/английском → нужен dual-lookup
- Non-Revit модели → нет Volume/Area параметров → BBox fallback снижает точность
- Большие модели (>100K элементов) → обход дерева может быть медленным (>30с)

**Решения:**
- PropertyHelper с массивами RU/EN имён
- BBox fallback с пометкой "approximation"
- Пагинация / лимит элементов / кэширование результата сканирования

**Критерии завершения:**
1. nw_catalog() возвращает те же категории что bim_catalog() для одной модели
2. nw_volumes(category="Walls") возвращает объёмы ±5% от bim_volumes
3. nw_levels() возвращает тот же список уровней что list_levels

**Пересмотреть план после этой фазы:**
- Какие PropertyCategories реально присутствуют в целевом NWD?
- Достаточно ли Revit-параметров или нужен Quantify?
- Скорость обхода — нужна ли оптимизация (Search API vs manual walk)?


### Фаза 2: Инспекция — inspect, search, summary, query (3-4 часа)

**Цель:** Возможность исследовать модель: найти элемент, посмотреть параметры, получить сводку.

**Deliverables:**
- C# route: POST /inspect → все параметры элемента по index/id
- C# route: POST /search → поиск элементов по свойствам
- C# route: GET /summary → агрегированная сводка (count, volume, area по категориям)
- C# route: POST /query → универсальный параметризованный запрос
- Python: nw_inspect, nw_search, nw_summary, nw_query

**C# — InspectRoute.cs:**
```csharp
// POST /inspect {"element_index": 42} или {"display_name": "Wall-001"}
public static object HandleInspect(HttpListenerRequest req)
{
    var body = ReadJsonBody(req);
    int index = body.GetValueOrDefault("element_index", -1);
    string name = body.GetValueOrDefault("display_name", "");

    ModelItem target = FindElement(doc, index, name);
    if (target == null) return new { error = "Element not found" };

    var props = new List<object>();
    foreach (PropertyCategory cat in target.PropertyCategories)
    {
        var catProps = new List<object>();
        foreach (DataProperty p in cat.Properties)
        {
            catProps.Add(new {
                name = p.DisplayName,
                value = p.Value.ToDisplayString(),
                type = p.Value.DataType.ToString()
            });
        }
        props.Add(new {
            category = cat.DisplayName,
            properties = catProps
        });
    }

    return new {
        display_name = target.DisplayName,
        has_geometry = target.HasGeometry,
        bbox = FormatBBox(target.BoundingBox()),
        property_categories = props,
        children_count = CountChildren(target)
    };
}
```

**C# — SearchRoute.cs:**
```csharp
// POST /search {"property": "Category", "value": "Walls", "limit": 100}
// Использует Navisworks Search API для эффективности
public static object HandleSearch(HttpListenerRequest req)
{
    var body = ReadJsonBody(req);
    string propName = body["property"];
    string propValue = body["value"];
    int limit = body.GetValueOrDefault("limit", 100);

    var search = new Search();
    search.SearchConditions.Add(
        SearchCondition.HasPropertyByDisplayName(
            /* category */ "Element", propName)
        .EqualValue(VariantData.FromDisplayString(propValue)));
    search.Selection.SelectAll();
    search.Locations = SearchLocations.DescendantsAndSelf;

    ModelItemCollection results = search.FindAll(doc, false);
    // ... format and return with limit
}
```

**C# — QueryRoute.cs (универсальный):**
```csharp
// POST /query
// {
//   "collect": ["category", "type", "level", "volume", "area", "length"],
//   "filter": {"category": "Walls"},
//   "group_by": "type",
//   "limit": 500,
//   "include_bbox": false
// }
```
Этот route — ядро системы. Он позволяет Python-стороне запрашивать
произвольные комбинации данных без новых C# routes.

**Python — nw_query (главный инструмент):**
```python
async def nw_query(
    collect: list[str] = ["category", "type", "count"],
    filter: dict = None,
    group_by: str = "type",
    limit: int = 500
) -> dict:
    """Универсальный запрос к Navisworks модели.
    collect: какие поля собирать (category, type, level, volume, area, length, id, name)
    filter: фильтр {property: value}
    group_by: группировка (type, level, category)
    """
    return await asyncio.to_thread(
        _nw_call, "/query", "POST",
        {"collect": collect, "filter": filter, "group_by": group_by, "limit": limit}
    )
```

**Риски:**
- Search API может быть медленным на больших моделях
- Некоторые PropertyCategories могут отсутствовать в не-Revit моделях

**Критерии завершения:**
1. nw_inspect(element_index=0) → все PropertyCategories первого элемента
2. nw_search(property="Category", value="Walls") → список стен с counts
3. nw_summary() → {total_elements, categories: [{name, count, volume_m3}]}
4. nw_query(collect=["type","volume"], filter={"category":"Walls"}, group_by="type") → работает

**Пересмотреть после фазы:**
- Нужен ли кэш результатов сканирования (scan-once, query-many)?
- Достаточно ли Search API или нужен ручной обход?


### Фаза 3: Отчётность — export_excel, vor_generate, vor_vs_nw, report (3-4 часа)

**Цель:** Генерация тендерных документов из NWD модели.

**Deliverables:**
- Python: nw_export_excel → Excel файл с каталогом и объёмами
- Python: nw_vor_generate → автоматическая генерация ВОР позиций
- Python: vor_vs_nw → сравнение ВОР заказчика с данными NW модели
- Python: nw_report → сводный Markdown отчёт

**ВАЖНО:** Эта фаза — чисто Python. C# routes из Фаз 1-2 уже дают все нужные данные.
Вся логика отчётности живёт на Python стороне (openpyxl, global_patterns.json).

**Python — nw_export_excel.py:**
```python
async def nw_export_excel(output_path: str = None, categories: list[str] = None) -> dict:
    """Экспорт данных NW модели в Excel. Аналог bim_export_excel."""
    # 1. Получить данные через nw_catalog + nw_volumes
    catalog = await nw_catalog(categories=categories)
    volumes = await nw_volumes(categories=categories)

    # 2. Создать Excel через openpyxl (аналогично bim_export_excel)
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "BIM Catalog"
    ws.append(["Category", "Type", "Count", "Volume m3", "Area m2"])
    # ... fill rows from catalog/volumes data
    wb.save(output_path)
    return {"status": "ok", "path": output_path, "rows": row_count}
```

**Python — nw_vor_generate.py:**
```python
async def nw_vor_generate(group_filter: str = "all", min_volume: float = 0.0) -> dict:
    """Генерация ВОР из NW модели. Адаптация bim_vor_generate."""
    # 1. Загрузить global_patterns.json (тот же файл что для Revit)
    patterns = _load_patterns()

    # 2. Получить сводку через nw_summary (аналог _fetch_bim_summary)
    summary = await nw_summary()

    # 3. Матчинг паттернов + генерация позиций
    # ... та же логика что в bim_vor_generate.py
    return {"positions": positions, "total_positions": len(positions)}
```

**Ключевое решение:** global_patterns.json — ОБЩИЙ для Revit и Navisworks.
Паттерны матчат по имени категории/типа, которое одинаковое в обоих источниках.

**Python — vor_vs_nw.py:**
Адаптация vor_vs_bim.py — вместо вызова Revit API вызывает nw_summary().

**Риски:**
- Если nw_summary даёт другую структуру чем bim_summary → нужна адаптация
- global_patterns.json может не покрывать NW-специфичные имена категорий

**Критерии завершения:**
1. nw_export_excel() → создаёт .xlsx файл с категориями и объёмами
2. nw_vor_generate() → возвращает те же позиции что bim_vor_generate для той же модели
3. vor_vs_nw(vor_data) → сравнение с корректными delta%

**Пересмотреть после фазы:**
- Нужны ли NW-специфичные паттерны в global_patterns.json?
- Формат nw_summary — совпадает ли с ожиданиями vor_generate?


### Фаза 4: Продвинутое — colorize, audit, execute_query (3 часа)

**Цель:** Визуализация и проверка качества модели.

**Deliverables:**
- C# route: POST /colorize → раскраска элементов по категории/параметру
- C# route: GET /audit → проверка качества модели
- Python: nw_colorize, nw_audit

**C# — ColorizeRoute.cs:**
```csharp
// POST /colorize {"by": "category", "palette": {"Walls": "#FF0000", "Floors": "#00FF00"}}
public static object HandleColorize(HttpListenerRequest req)
{
    var body = ReadJsonBody(req);
    // Navisworks Override Appearance:
    // doc.Models.OverridePermanently(item,
    //     new ModelItemOverrides(new DisplayOverride(Color.FromArgb(r,g,b))));
    // ВАЖНО: это мутирующая операция — см. P1.1 о потоках
}
```
**Примечание:** Раскраска в Navisworks проще чем в Revit — нет Transaction.
Но нужно вызывать из главного потока (P1.1 из REVIEW).

**C# — AuditRoute.cs:**
```csharp
// GET /audit
// Проверяет:
// 1. Элементы без категории
// 2. Элементы без геометрии (HasGeometry=false но не контейнер)
// 3. Нулевые объёмы у элементов с has_volume=true
// 4. Дублирующиеся элементы (одинаковый BBox + тип)
// 5. Элементы без Level
```

**Риски:**
- Colorize из background thread может не работать (P1.1)
- Audit на больших моделях может быть медленным

**Критерии завершения:**
1. nw_colorize(by="category") → элементы визуально раскрашены в Navisworks
2. nw_audit() → JSON с counts проблем по категориям

**Пересмотреть после фазы:**
- Нужна ли раскраска вообще? (может быть достаточно SelectionSet)
- Thread marshaling: работает ли colorize из ThreadPool?

---

### Фаза 5: Headless режим — NavisworksBatch (2-3 часа)

**Цель:** Batch операции без GUI Navisworks.

**Deliverables:**
- NavisworksBatch.exe: aggregate command → NWC+NWC → NWD
- NavisworksBatch.exe: export command → NWD → JSON/CSV
- Python: nw_aggregate (уже существует, адаптировать)

**C# — NavisworksBatch/Program.cs:**
```csharp
// Используем NavisworksApplication (Automation API)
// ВАЖНО: Navisworks Manage или Simulate лицензия нужна
static int CmdAggregate(List<string> inputs, string output)
{
    using (var app = new NavisworksApplication())
    {
        app.DisableProgress();
        if (inputs.Count > 0)
        {
            app.OpenFile(inputs[0]);
            for (int i = 1; i < inputs.Count; i++)
                app.AppendFile(inputs[i]);
            app.SaveFile(output);
        }
    }
    return 0;
}
```

**Python — navisworks_aggregate.py (адаптация):**
Текущий файл уже имеет:
- Автовыбор: plugin route → headless fallback
- Валидация файлов
- subprocess с timeout

Нужно:
- Убрать hardcoded пути (P2.3)
- Добавить конфиг NW_BATCH_EXE path

**Риски:**
- NavisworksApplication может не работать без лицензии
- app.OpenFile/SaveFile API может отличаться от ожидаемого (P1.3)

**Критерии завершения:**
1. `NavisworksBatch.exe aggregate --inputs AR.nwc KR.nwc --output federated.nwd` → файл создан
2. Python nw_aggregate(["AR.nwc", "KR.nwc"]) → {"status": "ok", "output": "federated.nwd"}

**Пересмотреть после фазы:**
- Нужен ли CmdExport (P1.4)? Возможно, данные через plugin routes достаточно.


---

## Детальные технические спецификации

### C# API: полный список маршрутов

```
GET  /status                → StatusRoute.Handle()
GET  /catalog               → CatalogRoute.Handle(req)          # Phase 1
GET  /volumes               → VolumesRoute.Handle(req)          # Phase 1
GET  /model_info            → ModelInfoRoute.Handle()            # Phase 1
GET  /levels                → LevelsRoute.Handle()               # Phase 1
GET  /models                → ModelsRoute.Handle()               # Phase 1
POST /inspect               → InspectRoute.Handle(req)           # Phase 2
POST /search                → SearchRoute.Handle(req)            # Phase 2
GET  /summary               → SummaryRoute.Handle()              # Phase 2
POST /query                 → QueryRoute.Handle(req)             # Phase 2
POST /colorize              → ColorizeRoute.Handle(req)          # Phase 4
GET  /audit                 → AuditRoute.Handle()                # Phase 4
POST /aggregate             → AggregateRoute.Handle(req)         # existing
```

### Navisworks PropertyCategories: что искать

**Для моделей из Revit (NWC):**

| PropertyCategory | Свойство | Что даёт | Единицы |
|-----------------|----------|----------|---------|
| Element | Category | Категория Revit (Walls, Floors...) | string |
| Element | Family | Семейство (Basic Wall, Floor...) | string |
| Element | Type | Тип (Кирпичная 380, Ж/б 200...) | string |
| Element | Id | Revit Element ID | int |
| Revit Element Parameters | Level | Уровень (01 Этаж, 02 Этаж) | string |
| Revit Element Parameters | Volume | Объём | cubic feet |
| Revit Element Parameters | Area | Площадь | square feet |
| Revit Element Parameters | Length | Длина | feet |
| Revit Element Parameters | Base Offset | Смещение от уровня | feet |
| Revit Element Parameters | Unconnected Height | Высота | feet |
| Revit Type Parameters | Width | Толщина стены | feet |
| Revit Type Parameters | Function | Функция (Exterior/Interior) | string |
| LcOaNode (Item) | Name | Отображаемое имя | string |
| LcOaNode (Item) | Type | "Geometry" / "Group" / "Layer" | string |

**Для моделей из IFC:**

| PropertyCategory | Свойство | Что даёт |
|-----------------|----------|----------|
| IFC | Entity Label | Номер сущности |
| IFC | Name | Имя элемента |
| IFC | IfcObjectType | Тип IFC |
| Pset_* | * | IFC Property Sets |

**Для моделей из AutoCAD/DWG:**

| PropertyCategory | Свойство | Что даёт |
|-----------------|----------|----------|
| Item | Layer | Слой AutoCAD |
| Item | Name | Имя блока |

### Обработка non-Revit моделей

```
Source Detection → "Revit" → точные параметры из PropertyCategories
                 → "IFC"   → IfcPropertySets (менее точно, но есть объёмы)
                 → "AutoCAD" → только BBox approximation
                 → "Unknown" → BBox + предупреждение
```

Для каждого ответа API добавляем поле `"source": "Revit"` / `"IFC"` / `"AutoCAD"`,
чтобы AI знал степень достоверности данных.

### Обработка ошибок и graceful degradation

| Ситуация | Поведение |
|----------|-----------|
| Navisworks не запущен | Python: `{"error": "Navisworks не запущен..."}` |
| Нет открытого файла | C#: `{"error": "No document open in Navisworks"}` |
| PropertyCategory отсутствует | Fallback на BBox / "Unknown" |
| Timeout (>60s) | Python: `{"error": "Timeout (60 s)..."}` + retry suggestion |
| Модель слишком большая | C#: `{"warning": "truncated", "limit": 500}` |
| Non-Revit модель | `{"source": "AutoCAD", "accuracy": "bbox_approximation"}` |


---

## Риски и зависимости

### Критические риски

| # | Риск | Вероятность | Влияние | Митигация |
|---|------|------------|---------|-----------|
| R1 | Navisworks DLLs недоступны для компиляции | Низкая | Блокер | Проверить наличие на машине ДО начала работы |
| R2 | PropertyCategories в целевом NWD отличаются от ожидаемых | Средняя | Высокое | Phase 1: первым делом /inspect на реальном NWD |
| R3 | Русские имена PropertyCategories | Высокая | Среднее | Dual-lookup (RU/EN) в PropertyHelper |
| R4 | Обход 100K+ элементов >60 секунд | Средняя | Среднее | Кэширование + пагинация + async |
| R5 | Colorize из background thread не работает | Высокая | Низкое | Отложить или использовать SelectionSet вместо Override |
| R6 | NavisworksApplication требует лицензию Manage | Средняя | Среднее | Проверить: есть ли лицензия на машине |

### Зависимости

| Зависимость | От кого | Блокирует |
|-------------|---------|-----------|
| Компиляция C# | Господин (Visual Studio) | Все фазы |
| Деплой плагина | Господин (копирование + перезапуск NW) | Тестирование |
| Реальный NWD файл | Заказчик | Валидация PropertyCategories |
| Navisworks Manage лицензия | IT | Phase 5 (headless) |

---

## Что НЕ делаем и почему

| Функция | Почему НЕ делаем |
|---------|-----------------|
| Clash Detection | Не нужен для тендерной расценки. Коллизии → % наценка, не блокер |
| TimeLiner (4D) | Не нужен для тендера |
| Presenter (рендеринг) | Не нужен для тендера |
| execute_code (произвольный C#) | Слишком сложно для v1. /query route покрывает 95% случаев |
| Quantify/Takeoff API | Нет публичного data API. Revit params из PropertyCategories достаточно |
| Viewpoints/Saved Views | Низкий приоритет для тендера |
| NWD → IFC конвертация | Не нужно — мы читаем данные, не конвертируем |

---

## Примерные трудозатраты

### По фазам (часы работы субагентов)

| Фаза | C# (написание) | Python | Тест/деплой | Итого |
|------|----------------|--------|-------------|-------|
| 0: P0 fixes | 1ч | 0.5ч | 0.5ч (Господин) | **2ч** |
| 1: Ядро | 3ч | 1.5ч | 0.5ч | **5ч** |
| 2: Инспекция | 2.5ч | 1ч | 0.5ч | **4ч** |
| 3: Отчётность | 0ч (нет C#) | 3ч | 0.5ч | **3.5ч** |
| 4: Продвинутое | 2ч | 0.5ч | 0.5ч | **3ч** |
| 5: Headless | 1.5ч | 0.5ч | 0.5ч | **2.5ч** |
| **ИТОГО** | **10ч** | **7ч** | **3ч** | **20ч** |

### По ролям (кто делает что)

| Роль | Задачи | Часы |
|------|--------|------|
| Sonnet-agent (руки) | Написание C# routes, Python tools, тесты | 15ч |
| Opus-agent (мозг) | Ревью каждой фазы, валидация API usage | 3ч |
| Господин | Компиляция, деплой, тест на реальном NWD | 2ч |
| **ИТОГО** | | **20ч** |

### Рекомендуемый порядок имплементации

```
День 1: Фаза 0 (2ч) → Фаза 1 (5ч) = 7ч
         → Господин компилирует, деплоит, тестит /status и /catalog
         → Если PropertyCategories OK → продолжаем
         → Если PropertyCategories NOK → пересмотр плана

День 2: Фаза 2 (4ч) → Фаза 3 (3.5ч) = 7.5ч
         → К этому моменту: полный тендерный пайплайн работает

День 3: Фаза 4 (3ч) → Фаза 5 (2.5ч) = 5.5ч
         → Finalization, тесты, документация
```

---

## Итоговая файловая структура (после всех фаз)

```
projects/revit-openclaw/
  navisworks-plugin/
    NavisworksRoutes.sln
    NavisworksRoutes/
      NavisworksRoutes.csproj
      PackageContents.xml            # (renamed from .addin)
      Plugin.cs
      RoutesServer.cs                # updated dispatch table
      Helpers/
        PropertyHelper.cs            # NEW: PropertyCategories utilities
        JsonHelper.cs                # NEW: ReadJsonBody, WriteJson
      Routes/
        StatusRoute.cs               # existing
        CatalogRoute.cs              # NEW Phase 1
        VolumesRoute.cs              # NEW Phase 1 (replaces QuantifyRoute)
        ModelInfoRoute.cs            # NEW Phase 1
        LevelsRoute.cs              # NEW Phase 1
        ModelsRoute.cs              # NEW Phase 1
        InspectRoute.cs             # NEW Phase 2
        SearchRoute.cs              # NEW Phase 2
        QueryRoute.cs               # NEW Phase 2
        SummaryRoute.cs             # NEW Phase 2
        ColorizeRoute.cs            # NEW Phase 4
        AuditRoute.cs               # NEW Phase 4
        AggregateRoute.cs           # existing
        QuantifyRoute.cs            # DELETED (replaced by VolumesRoute)
        ClashRoute.cs               # DELETED
    NavisworksBatch/
      NavisworksBatch.csproj
      Program.cs                     # updated
      Aggregator.cs                  # existing
  mcp-server-for-revit-python/
    custom_tools/
      _navisworks_client.py          # existing, updated
      _navisworks_constants.py       # NEW: NW CATEGORY_REGISTRY
      navisworks_catalog.py          # NEW Phase 1
      navisworks_volumes.py          # existing, rewritten
      navisworks_model_info.py       # NEW Phase 1
      navisworks_levels.py           # NEW Phase 1
      navisworks_inspect.py          # NEW Phase 2
      navisworks_search.py           # NEW Phase 2
      navisworks_summary.py          # NEW Phase 2
      navisworks_query.py            # NEW Phase 2
      navisworks_export_excel.py     # NEW Phase 3
      navisworks_vor_generate.py     # NEW Phase 3
      navisworks_vor_vs_nw.py        # NEW Phase 3
      navisworks_report.py           # NEW Phase 3
      navisworks_colorize.py         # NEW Phase 4
      navisworks_audit.py            # NEW Phase 4
      navisworks_aggregate.py        # existing, updated
      navisworks_status.py           # existing
      navisworks_clash.py            # DELETED
```

---

*Этот план — живой документ. После каждой фазы — СТОП, проверка, обновление плана.*
*Версия 1.0 — 2026-02-24*
