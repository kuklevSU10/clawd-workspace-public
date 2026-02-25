# Navisworks Integration Research — Opus Deep Analysis

**Дата:** 2026-02-23  
**Автор:** Claude Opus (субагент-исследователь)  
**Контекст:** Интеграция Navisworks с MCP-сервером СУ-10 (revit-openclaw)

---

## 1. Статус установки на машине

### Версия и компоненты
| Компонент | Статус | Путь |
|-----------|--------|------|
| **Navisworks Manage 2020** | ✅ Установлен | `C:\Program Files\Autodesk\Navisworks Manage 2020\` |
| **Navisworks Freedom 2020** | ✅ Установлен | `C:\Program Files\Autodesk\Navisworks Freedom 2020\` |
| **Navisworks Exporters 2023** | ✅ Установлен | Для экспорта NWC из Revit |
| **Roamer.exe (процесс)** | 🟢 Запущен | PID 29464, ~2.2 ГБ RAM |

### COM-доступность
| ProgID | Dispatch | GetActiveObject | Примечание |
|--------|----------|-----------------|------------|
| `Navisworks.Application` | ❌ Не зарегистрирован | ❌ | Нет в NW 2020 |
| `NavisworksIntegratedAPI.nwOpState` | ✅ Работает | ❌ | Требует контейнер окна |
| `NavisworksIntegratedAPI.nwControlSDI` | ✅ Работает | ❌ | Требует контейнер окна |
| `Navisworks.Document` / `.Document.17` | ✅ Работает | ❌ | OLE Document class |

**Вывод:** COM объекты создаются, но IntegratedAPI предназначен для **встраивания** в WinForms/WPF приложения, а не для внешней автоматизации запущенного Navisworks. Прямое подключение к работающему экземпляру НЕ поддерживается через COM.

### .NET API DLLs (доступны в папке установки)
- `Autodesk.Navisworks.Api.dll` — основной .NET API
- `Autodesk.Navisworks.Automation.dll` — автоматизация (открытие файлов, запуск плагинов)
- `Autodesk.Navisworks.Clash.dll` — Clash Detection
- `Autodesk.Navisworks.Takeoff.dll` — Quantification (объёмы)
- `Autodesk.Navisworks.Timeliner.dll` — 4D TimeLiner
- `Autodesk.Navisworks.ComApi.dll` — COM API managed wrapper
- `Autodesk.Navisworks.Interop.ComApi.dll` — COM Interop bridge

### Найденные NWD/NWC файлы
- **NWD:** 10+ файлов (3.5 МБ — 1853 МБ), в т.ч. `SOB_ATR_PD_K2_2022.nwd` (1.85 ГБ!)
- **NWC:** 10+ файлов (0.4 МБ — 91 МБ), разные дисциплины (АС, КР, ОВ)
- **Samples:** 9 NWD + Quantification примеры в папке Navisworks

### Python-библиотеки
| Библиотека | Статус | Применение |
|------------|--------|------------|
| win32com | ✅ OK | COM Automation |
| comtypes | ❌ Не установлен (можно pip install) | Альтернатива win32com |
| pythonnet/clr | ❌ Не установлен (Python 3.14 слишком новый!) | Загрузка .NET DLL |
| System | ❌ | Нужен pythonnet |


## 2. Топ-5 инструментов для тендерного отдела СУ-10

### Архитектурное решение (КРИТИЧНО)

Navisworks 2020 **НЕ имеет** `Navisworks.Application` COM-объект для внешней автоматизации.
Единственный полноценный способ работы — **C# плагин внутри Navisworks**, аналогично pyRevit Routes для Revit:

```
Revit:       pyRevit Routes (port 48884)  →  MCP Server (port 8000)  →  AI
Navisworks:  NW Plugin      (port 48885)  →  MCP Server (port 8000)  →  AI
```

Плагин: C# DLL, загружается при старте Navisworks, поднимает HTTP-сервер (HttpListener).
MCP-сервер добавляет navisworks-эндпоинты рядом с revit-эндпоинтами.

**Альтернатива (headless):** `Autodesk.Navisworks.Automation.NavisworksApplication` — работает
БЕЗ GUI! Можно запускать из Python через subprocess. Подходит для batch-операций.

---

### Инструмент 1: Clash Detection (Коллизии между разделами)

**Ценность для тендерного отдела:**
- Выявление пересечений КР/ОВиК/ЭЛ ДО тендера → точная оценка доп. работ
- Протоколирование коллизий для обоснования удорожания заказчику
- Кладка vs инженерия: проёмы в стенах, закладные, штробы

**API подход:** .NET Plugin (`Autodesk.Navisworks.Api.Clash` namespace)
- Классы: `DocumentClash`, `ClashTest`, `ClashResult`, `ClashResultGroup`
- `doc.GetClash().TestsData.TestsRunTest(test)` — запуск теста
- Результаты: статус, расстояние, точка пересечения, связанные элементы

**Пример кода (C# плагин):**
```csharp
[HttpGet("/clash/run")]
public string RunClashTest() {
    var doc = Application.MainDocument;
    var clash = doc.GetClash();
    var results = new List<object>();
    foreach (var test in clash.TestsData.Tests.OfType<ClashTest>()) {
        clash.TestsData.TestsRunTest(test);
        results.Add(new {
            name = test.DisplayName,
            clashCount = test.Children.Count,
            clashes = test.Children.OfType<ClashResult>()
                .Select(r => new { status = r.Status.ToString(), distance = r.Distance })
        });
    }
    return JsonConvert.SerializeObject(results);
}
```

**Сложность:** 3-4 часа

---

### Инструмент 2: Quantification (Объёмы независимо от Revit)

**Ценность для тендерного отдела:**
- Кросс-проверка объёмов bim_volumes из Revit
- Объёмы из NWC файлов других дисциплин (без лицензии Revit на каждую)
- Верификация ВОР: объём кладки в модели vs объём в смете

**API подход:** .NET Plugin (`Autodesk.Navisworks.Api.Takeoff` namespace)
- `doc.GetTakeoff()` → `DocumentTakeoff` с SQL-подобной БД
- `ItemTable`, `TakeoffVariable` для доступа к volume/area/length
- Можно выполнять SQL-запросы к внутренней БД Quantification

**Пример кода (C# плагин):**
```csharp
[HttpGet("/quantification/volumes")]
public string GetVolumes() {
    var doc = Application.MainDocument;
    var takeoff = doc.GetTakeoff();
    var items = takeoff.Items;
    var results = items.GetAllItems().Select(item => new {
        name = item.DisplayName,
        volume = item.GetVariable("Volume")?.Value,
        area = item.GetVariable("Area")?.Value
    });
    return JsonConvert.SerializeObject(results);
}
```

**Сложность:** 3-4 часа (Takeoff API сложнее, нужна настройка каталогов)

---

### Инструмент 3: Model Aggregation (Сборка федеративной модели)

**Ценность для тендерного отдела:**
- Автоматическая сборка NWC от всех дисциплин в единую модель
- Актуальная сводная модель при каждом обновлении раздела
- База для Clash Detection и Quantification

**API подход:** .NET Automation API — работает HEADLESS (без GUI!)

**Пример кода (C# консольное приложение):**
```csharp
using Autodesk.Navisworks.Api.Automation;

// Headless! Не нужен запущенный Navisworks.
var nwApp = new NavisworksApplication();
nwApp.DisableProgress();
nwApp.AppendFile(@"C:\Models\AR.nwc");  // Архитектура
nwApp.AppendFile(@"C:\Models\KR.nwc");  // Конструктив
nwApp.AppendFile(@"C:\Models\OV.nwc");  // ОВиК
nwApp.SaveFile(@"C:\Models\Federated.nwd");
nwApp.Dispose();
```

**Ключевой факт:** `NavisworksApplication` из `Automation.dll` работает без GUI!
Это позволяет запускать из Python через subprocess или как .NET tool.

**Сложность:** 1-2 часа (самый простой инструмент)

---

### Инструмент 4: Viewpoints + Export (Автоскриншоты и отчёты)

**Ценность для тендерного отдела:**
- Автоматический отчёт с визуализацией по каждому разделу
- Скриншоты коллизий для протоколов совещаний
- Экспорт видов для презентации заказчику

**API подход:** .NET Plugin (SavedViewpointsAPI + ExportImage)

**Пример кода (C# плагин):**
```csharp
[HttpGet("/viewpoints/export")]
public string ExportViewpoints(string outputDir) {
    var doc = Application.MainDocument;
    var viewpoints = doc.SavedViewpoints;
    var results = new List<string>();
    foreach (var vp in viewpoints.RootItem.Children) {
        doc.SavedViewpoints.CurrentSavedViewpoint = vp;
        string path = Path.Combine(outputDir, vp.DisplayName + ".png");
        doc.ActiveView.ExportImage(path, 1920, 1080);
        results.Add(path);
    }
    return JsonConvert.SerializeObject(results);
}
```

**Сложность:** 2-3 часа

---

### Инструмент 5: Search Sets (Поиск/выборка элементов)

**Ценность для тендерного отдела:**
- Выборка по категориям: "все стены", "все трубы D > 100мм"
- Фильтрация по дисциплине/уровню/материалу
- Основа для точечной Quantification и Clash Detection

**API подход:** .NET Plugin (Search API) или COM (nwOpState.SelectionSets)

**Пример кода (C# плагин):**
```csharp
[HttpGet("/search/query")]
public string SearchElements(string category, string property, string value) {
    var doc = Application.MainDocument;
    var search = new Search();
    search.SearchConditions.Add(
        SearchCondition.HasCategoryByDisplayName(category));
    search.Selection.SelectAll();
    search.Locations = SearchLocations.DescendantsAndSelf;
    var items = search.FindAll(doc, false);
    return JsonConvert.SerializeObject(new {
        count = items.Count,
        first100 = items.Take(100).Select(i => new {
            name = i.DisplayName, classname = i.ClassName
        })
    });
}
```

**Сложность:** 2-3 часа


## 3. Детальный план интеграции

### Обзор архитектуры

```
┌─────────────────────────────────────────────────────────┐
│                   OpenClaw AI Agent                      │
│                                                          │
│  bim_catalog  bim_volumes  nw_clash  nw_volumes  ...    │
└──────────────────────┬───────────────────────────────────┘
                       │ HTTP
          ┌────────────┴────────────┐
          │  MCP Server (port 8000) │
          └──────┬──────────┬───────┘
                 │          │
    HTTP :48884  │          │ HTTP :48885
                 │          │
    ┌────────────┴──┐  ┌────┴──────────────┐
    │ pyRevit Routes│  │ NW HTTP Plugin    │
    │ (inside Revit)│  │ (inside Navisworks)│
    └───────────────┘  └───────────────────┘
```

### Фаза 0: Инфраструктура C# проекта (2-3 часа)

**Цель:** Создать C# плагин-скелет, загружаемый в Navisworks Manage 2020.

```
navisworks-mcp/
├── NavisworksMCP.sln                    # Visual Studio Solution
├── NavisworksMCP/
│   ├── NavisworksMCP.csproj             # .NET Framework 4.7 (NW 2020)
│   ├── Plugin.cs                        # Entry point: AddInPlugin
│   ├── HttpServer.cs                    # HttpListener на порту 48885
│   ├── PackageContents.xml              # Navisworks package manifest
│   └── Routes/
│       └── HealthRoute.cs              # GET /health → version, status
├── deploy.ps1                           # Копирует DLL в Plugins папку NW
└── README.md
```

**Тесты:**
- Navisworks загружает плагин без ошибок
- `curl http://localhost:48885/health` возвращает JSON с версией NW
- Плагин не падает при закрытии/открытии файлов

**Ключевые решения:**
- Target Framework: .NET Framework 4.7 (Navisworks 2020 требует 4.7, не 4.8)
- Ссылки: `Autodesk.Navisworks.Api.dll` из папки установки
- Deployment: копируем DLL в `%AppData%\Autodesk Navisworks Manage 2020\Plugins\`

---

### Фаза 1: Базовые инструменты (3-4 часа)

**Цель:** Чтение модели — элементы, свойства, файлы.

```
navisworks-mcp/NavisworksMCP/Routes/
├── ModelRoute.cs       # GET /model/info → имя файла, кол-во элементов, размер
├── ElementsRoute.cs    # GET /elements?category=Walls → список элементов
├── PropertiesRoute.cs  # GET /properties/{id} → свойства элемента
├── FilesRoute.cs       # GET /files → список загруженных NWC/NWD
└── ExportRoute.cs      # POST /export/image → скриншот текущего вида
```

**Тесты:**
- Открыть `SOB_ATR_PD_K2_2022.nwd` → `/model/info` возвращает данные
- `/elements?category=Wall` → список стен с BoundingBox
- `/export/image` → PNG файл текущего вида

**Новые MCP tools:**
```python
# В mcp-server-for-revit-python/custom_tools/
nw_model_info.py    # → nw_model_info tool
nw_elements.py      # → nw_elements tool
nw_export.py        # → nw_export tool
```

---

### Фаза 2: Clash Detection (3-4 часа)

**Цель:** Запуск и чтение результатов clash-тестов.

```
navisworks-mcp/NavisworksMCP/Routes/
├── ClashRoute.cs       # GET /clash/tests → список тестов
│                       # POST /clash/run/{testName} → запуск теста
│                       # GET /clash/results/{testName} → результаты
└── ClashExportRoute.cs # GET /clash/export/{testName} → HTML/JSON отчёт
```

**Тесты:**
- Существующие clash-тесты в NWD → корректный JSON с результатами
- Новый тест (КР vs ОВиК) → список коллизий с координатами
- Экспорт отчёта в HTML с изображениями

**Новые MCP tools:**
```python
nw_clash_tests.py    # → nw_clash_tests tool
nw_clash_run.py      # → nw_clash_run tool
nw_clash_report.py   # → nw_clash_report tool
```

---

### Фаза 3: Quantification / объёмы (3-4 часа)

**Цель:** Извлечение объёмов для сверки с bim_volumes.

```
navisworks-mcp/NavisworksMCP/Routes/
├── QuantRoute.cs       # GET /quantification/summary → сводка объёмов
│                       # GET /quantification/by-category → объёмы по категориям
│                       # GET /quantification/compare → сравнение с Revit данными
└── SearchRoute.cs      # POST /search → поиск элементов по критериям
```

**Тесты:**
- Quantification summary из реального NWD
- Сравнение объёмов стен NW vs `bim_volumes` → отклонение < 5%
- Поиск "все стены этаж 3" → JSON с объёмами

**Новые MCP tools:**
```python
nw_volumes.py        # → nw_volumes tool
nw_search.py         # → nw_search tool
vor_vs_nw.py         # → vor_vs_nw tool (сравнение ВОР с NW объёмами)
```

---

### Фаза 4: MCP интеграция + E2E (2-3 часа)

**Цель:** Полная интеграция в MCP-сервер и mcporter.

```
# В mcp-server-for-revit-python/
custom_tools/
├── nw_model_info.py     # Базовая информация о модели NW
├── nw_elements.py       # Элементы и свойства
├── nw_clash_run.py      # Запуск Clash Detection
├── nw_clash_report.py   # Отчёт по коллизиям
├── nw_volumes.py        # Quantification объёмы
├── nw_search.py         # Поиск элементов
├── nw_export.py         # Экспорт изображений
└── vor_vs_nw.py         # Сравнение ВОР с NW
```

**E2E тест:**
```
AI: "Покажи коллизии между конструктивом и ОВиК"
→ MCP: nw_clash_run(test="КР vs ОВиК")
→ HTTP: POST http://localhost:48885/clash/run/КР_vs_ОВиК
→ Navisworks: запуск теста, сбор результатов
→ AI: "Найдено 47 коллизий. Критических: 12 (пересечение балок с воздуховодами)..."
```

**Конфигурация:**
```json
// mcporter.json — добавить navisworks порт
{
  "navisworks": {
    "port": 48885,
    "healthEndpoint": "/health"
  }
}
```

---

### Суммарная оценка времени

| Фаза | Часы | Зависимости |
|------|------|-------------|
| Фаза 0: Инфраструктура | 2-3 ч | Visual Studio, NW 2020 SDK |
| Фаза 1: Базовые инструменты | 3-4 ч | Фаза 0 |
| Фаза 2: Clash Detection | 3-4 ч | Фаза 1 |
| Фаза 3: Quantification | 3-4 ч | Фаза 1 |
| Фаза 4: MCP интеграция | 2-3 ч | Фазы 1-3 |
| **ИТОГО** | **13-18 ч** | **~2-3 рабочих дня** |

Фазы 2 и 3 можно делать параллельно после Фазы 1.


## 4. Риски и блокеры

### Риск 1: COM Automation недоступен напрямую
- **Проблема:** `Navisworks.Application` не зарегистрирован в NW 2020. IntegratedAPI требует контейнер окна.
- **Импакт:** Невозможно управлять запущенным Navisworks из внешнего Python-скрипта.
- **Митигация (Plan A):** C# плагин внутри Navisworks с HTTP-сервером — **рабочий подход**, проверен на pyRevit.
- **Митигация (Plan B):** `NavisworksApplication` (Automation.dll) для headless batch-операций.
- **Митигация (Plan C):** Установить Navisworks 2024/2025 (возможно, имеет лучшую COM поддержку).

### Риск 2: Python 3.14 несовместим с pythonnet
- **Проблема:** pythonnet (для загрузки .NET DLL) не собирается на Python 3.14.
- **Импакт:** Нельзя загружать Navisworks .NET DLL напрямую из Python.
- **Митигация:** Используем C# плагин (не нужен pythonnet). Python общается через HTTP.

### Риск 3: Navisworks 2020 — устаревшая версия
- **Проблема:** NW 2020 = API версии 17. Документация и примеры в основном для 2024+.
- **Импакт:** Некоторые API могут отсутствовать (например, улучшения Clash API).
- **Митигация:** Основные API (Clash, Takeoff, Timeliner) стабильны с 2018. Samples в папке работают.
- **Внимание:** .NET Framework 4.7 (не 4.8!). Проверить при создании csproj.

### Риск 4: Производительность на больших моделях
- **Проблема:** `SOB_ATR_PD_K2_2022.nwd` = 1.85 ГБ, Navisworks потребляет 2.2 ГБ RAM.
- **Импакт:** Clash Detection и Quantification на таких моделях могут занять минуты.
- **Митигация:** Асинхронные эндпоинты с прогрессом. Кэширование результатов. Timeout в MCP.

### Риск 5: Лицензионные ограничения
- **Проблема:** API работает только в Navisworks **Manage** (не Freedom, не Simulate).
- **Импакт:** Clash Detection и Quantification доступны ТОЛЬКО в Manage.
- **Текущий статус:** ✅ Manage 2020 установлен. Лицензия активна (Navisworks запущен).
- **Митигация:** Для Freedom-пользователей — только просмотр NWD (без API).

### Риск 6: Visual Studio / C# компетенции
- **Проблема:** Разработка плагина требует C# и Visual Studio.
- **Импакт:** Нужен VS 2019+ с .NET Framework 4.7 targeting pack.
- **Митигация:** Проверить наличие VS на машине. Шаблон плагина прост (~200 строк).

### Риск 7: NWD файлы не привязаны к конкретным тендерам
- **Проблема:** Найденные NWD файлы — разрозненные, нет структуры.
- **Импакт:** Нужна договорённость о размещении моделей для каждого тендера.
- **Митигация:** Создать конвенцию: `D:\BIM\{Проект}\federated.nwd`

---

## 5. Оценка ROI для тендерного отдела

### Какие задачи ускорятся

| Задача | Сейчас | С Navisworks MCP | Экономия |
|--------|--------|-------------------|----------|
| Проверка коллизий КР/ОВиК | 2-4 часа вручную | 5 мин (запрос AI) | **90%** |
| Кросс-проверка объёмов ВОР | 1-2 часа (ручное сравнение) | 2 мин (vor_vs_nw) | **95%** |
| Сборка федеративной модели | 30 мин (вручную добавлять NWC) | 1 мин (автосборка) | **95%** |
| Экспорт видов для протокола | 20-40 мин | 2 мин (batch export) | **90%** |
| Поиск элементов по критериям | 10-15 мин на запрос | 10 сек | **98%** |

### Конкретные сценарии использования

**Кладка:** "Покажи все стены на этаже 3, проверь коллизии с ОВиК, дай объём кладки."
→ nw_search(стены, этаж 3) + nw_clash_run(Стены vs ОВиК) + nw_volumes(стены) = 30 сек.

**Монолит:** "Сравни объёмы фундаментов в модели vs ВОР."
→ nw_volumes(фундаменты) + vor_vs_nw(раздел=фундаменты) = 20 сек.

**Кровля:** "Есть ли коллизии кровельных конструкций с вентиляцией?"
→ nw_clash_run(Кровля vs ОВиК) → отчёт с координатами и скриншотами.

### Приоритет реализации

1. **Фаза 0+1** (инфраструктура + базовые) — **НАИВЫСШИЙ** — открывает все остальные
2. **Фаза 3** (Quantification) — **ВЫСОКИЙ** — прямая ценность для ВОР-проверки
3. **Фаза 2** (Clash Detection) — **ВЫСОКИЙ** — коллизии = деньги
4. **Фаза 4** (MCP интеграция) — **СРЕДНИЙ** — без этого нет удобства AI
5. **Model Aggregation** — **НИЗКИЙ** — можно делать вручную пока

### Суммарный ROI

- **Инвестиция:** 13-18 часов разработки (~2-3 рабочих дня)
- **Экономия:** 3-5 часов на КАЖДЫЙ тендер (коллизии + объёмы + отчёты)
- **Окупаемость:** после 4-5 тендеров (2-3 недели)
- **Бонус:** Качество → меньше ошибок в сметах → меньше потерь на стройке

---

## Приложение A: Быстрый старт для разработчика

### Проверка готовности
```powershell
# 1. Navisworks запущен?
tasklist /fi "IMAGENAME eq Roamer.exe"

# 2. Visual Studio есть?
Get-ChildItem "C:\Program Files\Microsoft Visual Studio\" -Directory

# 3. .NET Framework 4.7?
Get-ChildItem "C:\Program Files (x86)\Reference Assemblies\Microsoft\Framework\.NETFramework\" -Directory
```

### Минимальный плагин (Plugin.cs)
```csharp
using Autodesk.Navisworks.Api.Plugins;
using System.Net;
using System.Threading;

[Plugin("NavisworksMCP", "SU10", DisplayName = "Navisworks MCP Server")]
[AddInPlugin(AddInLocation.None)] // Без кнопки в UI
public class NavisworksMCPPlugin : AddInPlugin {
    private HttpListener _listener;
    private Thread _serverThread;
    
    public override int Execute(params string[] parameters) {
        _listener = new HttpListener();
        _listener.Prefixes.Add("http://localhost:48885/");
        _listener.Start();
        
        _serverThread = new Thread(HandleRequests) { IsBackground = true };
        _serverThread.Start();
        return 0;
    }
    
    private void HandleRequests() {
        while (_listener.IsListening) {
            var ctx = _listener.GetContext();
            // Route to handlers...
            var response = "{ \"status\": \"ok\", \"version\": \"NW2020\" }";
            var buffer = System.Text.Encoding.UTF8.GetBytes(response);
            ctx.Response.ContentType = "application/json";
            ctx.Response.OutputStream.Write(buffer, 0, buffer.Length);
            ctx.Response.Close();
        }
    }
}
```

### PackageContents.xml
```xml
<?xml version="1.0" encoding="utf-8"?>
<ApplicationPackage SchemaVersion="1.0"
  ProductCode="{GUID}" Name="NavisworksMCP" Version="1.0.0">
  <Components>
    <RuntimeRequirements OS="Win64"
      Platform="Navisworks" SeriesMin="Nw17" SeriesMax="Nw21" />
    <ComponentEntry ModuleName="./NavisworksMCP.dll"
      AppType="ManagedPlugin" />
  </Components>
</ApplicationPackage>
```

