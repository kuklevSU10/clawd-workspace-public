# REVIEW_NAVISWORKS.md — Opus Code Review

**Дата:** 2026-02-23  
**Автор:** Claude Opus  
**Scope:** C# Plugin (NavisworksRoutes) + C# Batch (NavisworksBatch) + Python MCP tools (5 файлов)  
**Метод:** Построчный анализ + верификация API через Navisworks 2018/2020 документацию

---

## Score: 6/10

Архитектура отличная, Python-сторона чистая, но C# содержит 5 ошибок компиляции в routes и неверное использование Takeoff API. Без исправлений P0 плагин **не скомпилируется**.

---

## P0 — Критические блокеры (ОБЯЗАТЕЛЬНО исправить)

### P0.1 — `ModelItem.IsGeometry` не существует → `HasGeometry`

**Файл:** `NavisworksRoutes/Routes/QuantifyRoute.cs`, строка ~80  
**Проблема:** `ModelItem.IsGeometry` не является членом класса `ModelItem`. Правильное свойство — `HasGeometry`.  
**Результат:** Compilation error CS1061.

```csharp
// ❌ ТЕКУЩИЙ КОД (не скомпилируется):
if (item.IsGeometry)

// ✅ ИСПРАВЛЕНИЕ:
if (item.HasGeometry)
```

**Источник:** [apidocs.co/navisworks/2018 — ModelItem Members](https://apidocs.co/apps/navisworks/2018/P_Autodesk_Navisworks_Api_ModelItem_Geometry.htm)

---

### P0.2 — `doc.GetTakeoff()` не существует

**Файл:** `NavisworksRoutes/Routes/QuantifyRoute.cs`, строка ~40  
**Проблема:** Нет extension method `GetTakeoff()` аналогичного `GetClash()`. Takeoff API работает через `DocumentTakeoff` из namespace `Autodesk.Navisworks.Api.Takeoff`, доступный через Document Parts.

**Результат:** Compilation error CS1061.

```csharp
// ❌ ТЕКУЩИЙ КОД (не скомпилируется):
var takeoffPlugin = doc.GetTakeoff();

// ✅ ВОЗМОЖНОЕ ИСПРАВЛЕНИЕ (требует проверки на реальной установке):
// Вариант A: Через DocumentParts
// using Autodesk.Navisworks.Api.Takeoff;
// var takeoff = doc.GetTakeoff(); // НЕТ такого метода
// Нужно использовать DocumentTakeoff через рефлексию document parts

// Вариант B (рекомендую): Убрать Takeoff ветку, оставить только BBox fallback
// Takeoff API слишком сложен для первой версии
```

---

### P0.3 — Takeoff API: `CatalogItems`, `Volume`, `CategoryName` не существуют

**Файл:** `NavisworksRoutes/Routes/QuantifyRoute.cs`, строки ~45-55  
**Проблема:** Весь блок `GetVolumesFromTakeoff()` использует несуществующий API. Takeoff API оперирует понятиями `TakeoffTable`, `TakeoffVariable`, `TakeoffSelection` — совершенно другая модель.

```csharp
// ❌ ТЕКУЩИЙ КОД (полностью вымышленный API):
foreach (var item in takeoffPlugin.CatalogItems)  // нет CatalogItems
{
    string cat = item.CategoryName ?? "Unknown";   // нет CategoryName
    double vol = item.Volume;                      // нет Volume
}
```

**Рекомендация:** В первой версии оставить **только BBox fallback**. Метод `GetVolumesFromTakeoff()` убрать или заменить заглушкой с `throw new NotSupportedException("Takeoff API integration planned for v2")`. Корректная интеграция с Takeoff API — отдельная задача на 4-6 часов.

---

### P0.4 — `foreach` по `test.Children` с явным приведением типа → `InvalidCastException`

**Файл:** `NavisworksRoutes/Routes/ClashRoute.cs`, строки ~36-51 и ~116-127  
**Проблема:** `test.Children` (тип `SavedItemCollection`) содержит **смесь** `ClashResult` и `ClashResultGroup`. Конструкция `foreach (ClashResultGroup group in test.Children)` пытается привести **каждый** элемент к `ClashResultGroup`, и при встрече `ClashResult` бросает `InvalidCastException`.

Аналогично: `foreach (ClashResult result in test.Children)` упадёт на элементах `ClashResultGroup`.

```csharp
// ❌ ТЕКУЩИЙ КОД (HandleList — двойной проход, оба падают):
foreach (ClashResultGroup group in test.Children)  // CRASH на ClashResult
{
    foreach (ClashResult result in group.Children) { ... }
}
foreach (ClashResult result in test.Children)      // CRASH на ClashResultGroup
{
    ...
}

// ✅ ИСПРАВЛЕНИЕ (один проход с проверкой типа):
foreach (SavedItem child in test.Children)
{
    if (child is ClashResultGroup group)
    {
        foreach (SavedItem subChild in group.Children)
        {
            if (subChild is ClashResult result)
            {
                string key = result.Status.ToString();
                if (byStatus.ContainsKey(key))
                    byStatus[key]++;
            }
        }
    }
    else if (child is ClashResult result)
    {
        string key = result.Status.ToString();
        if (byStatus.ContainsKey(key))
            byStatus[key]++;
    }
}
```

**То же исправление нужно в `CollectClashResults()` (строки ~116-127):**
```csharp
private static void CollectClashResults(ClashTest test, List<object> clashes)
{
    foreach (SavedItem child in test.Children)
    {
        if (child is ClashResultGroup group)
        {
            foreach (SavedItem subChild in group.Children)
            {
                if (subChild is ClashResult result)
                    clashes.Add(FormatClashResult(result));
            }
        }
        else if (child is ClashResult result)
        {
            clashes.Add(FormatClashResult(result));
        }
    }
}
```

**Источник:** [GitHub — Forge-Navisworks-ClashTest/Class1.cs](https://github.com/xiaodongliang/Forge-Navisworks-ClashTest/blob/master/Navisworks%20Plugin/Class1.cs) — итерирует как `SavedItem`, затем приводит через `as`.

---

### P0.5 — `.addin` файл должен называться `PackageContents.xml`

**Файл:** `NavisworksRoutes/navisworks_routes.addin`  
**Проблема:** Файл использует XML-схему `ApplicationPackage` (формат `.bundle`), но называется `.addin`. Для `.bundle` деплоя в `C:\ProgramData\Autodesk\ApplicationPlugins\NavisworksRoutes.bundle\` файл **ОБЯЗАН** называться `PackageContents.xml`. Navisworks ищет именно это имя.

**Результат:** Плагин не загрузится — Navisworks не найдёт манифест.

```
// ❌ ТЕКУЩЕЕ:
NavisworksRoutes.bundle/
  navisworks_routes.addin    ← Navisworks НЕ читает этот файл
  NavisworksRoutes.dll

// ✅ ИСПРАВЛЕНИЕ:
NavisworksRoutes.bundle/
  PackageContents.xml        ← Navisworks ИЩЕТ именно этот файл
  NavisworksRoutes.dll
  Newtonsoft.Json.dll
```

**Действие:** Переименовать `navisworks_routes.addin` → `PackageContents.xml`. Обновить README_NAVISWORKS.md.

---

## P1 — Важные улучшения (без них работа ненадёжна)

### P1.1 — Мутирующие операции вызываются из ThreadPool вместо главного потока

**Файлы:** `ClashRoute.cs` (RunTest), `AggregateRoute.cs` (AppendFile, SaveFile)  
**Проблема:** `RoutesServer.HandleRequest()` диспатчит обработку через `ThreadPool.QueueUserWorkItem()`. Читающие операции (GET /status, GET /clash/list) скорее всего будут работать. Но **мутирующие** вызовы — `RunTest()`, `AppendFile()`, `SaveFile()` — могут вызвать undefined behavior или тихие ошибки при вызове из фонового потока.

Navisworks менее строг чем Revit в отношении потоков, но операции, изменяющие документ, рекомендуется выполнять в главном потоке.

**Рекомендация (для v2):** Реализовать маршалинг через `Control.Invoke()` или кастомный `SynchronizationContext`, аналогично тому как pyRevit Routes использует `ExternalEvent` в Revit. Для первой версии — задокументировать как известное ограничение и тестировать эмпирически.

---

### P1.2 — BoundingBox объёмы без конвертации единиц

**Файл:** `QuantifyRoute.cs`, fallback метод `GetVolumesFromBoundingBox()`  
**Проблема:** Внутренние единицы Navisworks зависят от модели (могут быть футы, миллиметры, метры). Код возвращает `volume_m3`, но не конвертирует. Если модель в футах → объёмы будут в кубических футах, а в JSON будет написано `volume_m3`.

**Рекомендация:** Добавить определение единиц модели через `doc.Units` и коэффициент конвертации. Или переименовать поле в `volume_internal_units` и добавить поле `units`.

```csharp
// Определение единиц:
var units = doc.Units;  // возвращает Units enum (Meters, Feet, etc.)
double toMeters = units == Units.Feet ? 0.3048 : 1.0; // упрощённо
double volumeM3 = rawVolume * Math.Pow(toMeters, 3);
```

---

### P1.3 — NavisworksBatch: `app.ActiveDocument` может не работать

**Файл:** `NavisworksBatch/Aggregator.cs`, строка ~33; `Program.cs`, строка ~95  
**Проблема:** `NavisworksApplication` (Automation API) может не иметь свойства `ActiveDocument`. В automation mode файл открывается через `app.OpenFile()`, но дальнейшие операции (`AppendFile`, `SaveFile`) могут вызываться напрямую на `app`, а не через `doc`.

**Рекомендация:** Проверить при компиляции. Если `ActiveDocument` не компилируется, использовать:
```csharp
app.OpenFile(inputs[0]);
for (int i = 1; i < inputs.Count; i++)
    app.AppendFile(inputs[i]);
app.SaveFile(outputPath);
```

---

### P1.4 — NavisworksBatch CmdExport: вероятно нерабочий API

**Файл:** `NavisworksBatch/Program.cs`, строки ~95-135  
**Проблема:** Несколько сомнительных вызовов:
- `doc.CurrentViewpoint.SavedItems` — SavedItems не на CurrentViewpoint, а в `doc.SavedViewpoints`
- `doc.RenderToImage()` — метод может не существовать в Automation API
- Pattern matching `savedViewpoint is Viewpoint vp` — SavedViewpoint ≠ Viewpoint

**Рекомендация:** CmdExport — второстепенная функция. Пометить как `// TODO: verify API` и не включать в первоначальное тестирование.

---

### P1.5 — `Autodesk.Navisworks.Takeoff.dll` — проверить наличие

**Файл:** `NavisworksRoutes.csproj`, строка ~50  
**Проблема:** DLL `Autodesk.Navisworks.Takeoff.dll` может не существовать как отдельная сборка в Navisworks 2020. Takeoff API может быть частью `Autodesk.Navisworks.Api.dll`.

**Действие:** Проверить наличие файла `C:\Program Files\Autodesk\Navisworks Manage 2020\Autodesk.Navisworks.Takeoff.dll` на машине. Если отсутствует — удалить Reference из csproj.

---

## P2 — Рекомендации

### P2.1 — RoutesServer.Stop() не вызывает Close() и не ждёт завершения потока
```csharp
// Рекомендация:
public void Stop()
{
    _running = false;
    try { _listener?.Stop(); } catch { }
    try { _listener?.Close(); } catch { }         // добавить
    _listenerThread?.Join(TimeSpan.FromSeconds(3)); // добавить
}
```

### P2.2 — Python: ненужные fallback-и для Python 2
`navisworks_clash.py` и `navisworks_volumes.py` содержат `try: from urllib.parse ... except: from urllib ...`. MCP сервер работает на CPython 3.10+, Python 2 fallback не нужен. Убрать для чистоты.

### P2.3 — Python: hardcoded пути к NavisworksBatch.exe
`navisworks_aggregate.py` содержит абсолютные пути. Лучше использовать переменную окружения или конфиг.

### P2.4 — NavisworksBatch CmdClash возвращает exit code 0 (success) будучи заглушкой
```csharp
// Текущее: return 0; (вводит в заблуждение)
// Рекомендация: return 1; + Console.Error.WriteLine("Not implemented")
```

### P2.5 — Логирование
`Debug.WriteLine()` — OK для отладки, но в продакшне лог теряется. Рекомендую файловый лог в `%TEMP%\NavisworksRoutes.log` для диагностики проблем пользователем.

### P2.6 — README_NAVISWORKS.md ссылается на `navisworks_routes.addin`
Обновить после переименования в `PackageContents.xml` (см. P0.5).

---

## Что сделано хорошо

### ✅ Архитектура — отлично
- Зеркалит pyRevit Routes (порт 48884) → знакомый паттерн
- Чёткое разделение: Plugin.cs (lifecycle) → RoutesServer.cs (HTTP) → Routes/* (бизнес-логика)
- Два пути агрегации (plugin + headless batch) — умное решение

### ✅ RoutesServer.cs — отлично
- Background thread для listener loop, ThreadPool для запросов
- CORS headers для отладки из браузера
- OPTIONS preflight обработка
- try/catch на каждом уровне
- Чистый dispatch по path + method

### ✅ Plugin.cs — хорошо
- `OnLoaded()` + `OnUnloading()` — правильный lifecycle
- `lock` на singleton-сервере
- `static volatile` для потокобезопасности

### ✅ Python MCP tools — отлично
- `asyncio.to_thread()` — не блокирует MCP event loop
- `_nw_call()` с дифференцированными таймаутами (30s GET, 120s POST)
- Graceful degradation: ConnectionError → понятное сообщение на русском
- `_nw_is_available()` для быстрой проверки доступности
- `register_*_tools()` — унифицированная регистрация

### ✅ navisworks_aggregate.py — отлично
- Автовыбор метода (plugin → headless fallback)
- Валидация файлов до отправки
- subprocess с timeout (300s)
- Правильная обработка exit codes

### ✅ Документация — отлично
- README_NAVISWORKS.md: чёткая структура, пошаговая установка, API reference, troubleshooting
- NAVISWORKS_PLAN.md: детальное планирование фаз

### ✅ .addin / PackageContents.xml — хорошо (кроме имени файла)
- `LoadOnNavisworksStartup="true"` — правильно
- `SeriesMin="Nw20" SeriesMax="Nw25"` — поддержка NW 2020-2025
- `ClassName` указывает на правильный полный путь класса

---

## Вердикт

### NEEDS_FIXES

**Блокеры компиляции (P0.1–P0.4):**
Четыре ошибки компиляции в C# коде не дадут собрать DLL. Исправления прямолинейны (5-10 минут каждое), кроме P0.2-P0.3 (Takeoff API), где рекомендую убрать Takeoff ветку и оставить только BBox fallback.

**Блокер деплоя (P0.5):**
Переименование `.addin` → `PackageContents.xml` — 1 минута.

**Оценка трудозатрат на исправление:**
- P0 исправления: 30-60 минут
- P1 (thread marshaling): отложить на v2
- Итого до работающего MVP: **~1 час**

**После исправления P0 → Score: 8/10**
