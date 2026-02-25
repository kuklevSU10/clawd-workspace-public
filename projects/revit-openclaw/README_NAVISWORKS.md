# Navisworks MCP Integration

**Версия:** 1.0.0  
**Дата:** 2026-02-23  
**Статус:** Код готов, требует компиляции C# и деплоя плагина

---

## Архитектура

```
Navisworks ─── C# Plugin (NW Routes) ─── port 48885 ─── Python MCP ─── AI
Revit      ─── pyRevit Routes        ─── port 48884 ─── Python MCP ─── AI
                                                  ↓
                                       MCP Server (port 8000)
                                       30 BIM tools + 5 NW tools
```

### Новые MCP инструменты (5 штук)

| Tool | Описание |
|------|----------|
| `get_navisworks_status` | Статус NW: версия, открытый файл, кол-во элементов |
| `nw_get_clashes` | Список Clash Detective тестов и коллизий |
| `nw_run_clash` | Запустить тест, получить все коллизии |
| `nw_get_volumes` | Объёмы по категориям (Quantification / BBox fallback) |
| `nw_aggregate_models` | Собрать NWD из NWC файлов (headless или через плагин) |

---

## Структура файлов

```
projects/revit-openclaw/
├── navisworks-plugin/
│   ├── NavisworksRoutes.sln              ← Открыть в Visual Studio
│   ├── NavisworksRoutes.bundle/          ← Deploy bundle (копировать целиком)
│   │   ├── PackageContents.xml           ← Манифест плагина (NW2020+)
│   │   └── Contents/
│   │       ├── NavisworksRoutes.dll      ← Скопировать после Build
│   │       └── Newtonsoft.Json.dll       ← Скопировать после Build
│   ├── NavisworksRoutes/
│   │   ├── NavisworksRoutes.csproj       ← .NET 4.8 DLL
│   │   ├── navisworks_routes.addin       ← (устарел, заменён PackageContents.xml)
│   │   ├── packages.config               ← Newtonsoft.Json NuGet
│   │   ├── Plugin.cs                     ← AddInPlugin (OnLoaded/OnUnloading)
│   │   ├── RoutesServer.cs               ← HttpListener, dispatch routes
│   │   └── Routes/
│   │       ├── StatusRoute.cs            ← GET /status
│   │       ├── ClashRoute.cs             ← GET/POST /clash/*
│   │       ├── QuantifyRoute.cs          ← GET /quantify/volumes
│   │       └── AggregateRoute.cs         ← POST /aggregate
│   └── NavisworksBatch/
│       ├── NavisworksBatch.csproj        ← .NET 4.8 Console EXE
│       ├── Program.cs                    ← CLI: aggregate/export/clash
│       └── Aggregator.cs                 ← AppendFile + SaveFile logic
└── mcp-server-for-revit-python/
    └── custom_tools/
        ├── _navisworks_client.py         ← HTTP клиент (NW_BASE=:48885)
        ├── navisworks_status.py          ← get_navisworks_status()
        ├── navisworks_clash.py           ← nw_get_clashes, nw_run_clash
        ├── navisworks_volumes.py         ← nw_get_volumes()
        └── navisworks_aggregate.py       ← nw_aggregate_models()
```

---

## Инструкция по установке (для Господина)

### Шаг 1: Компиляция NavisworksRoutes.dll

1. Открыть файл в Visual Studio 2022:
   ```
   projects\revit-openclaw\navisworks-plugin\NavisworksRoutes.sln
   ```

2. Восстановить NuGet пакеты (один раз):
   - Menu → Tools → NuGet Package Manager → **Restore NuGet Packages**
   - Или в Package Manager Console: `Update-Package -reinstall`

3. Убедиться что DLL-ки Navisworks доступны:
   ```
   C:\Program Files\Autodesk\Navisworks Manage 2020\Autodesk.Navisworks.Api.dll
   C:\Program Files\Autodesk\Navisworks Manage 2020\Autodesk.Navisworks.Automation.dll
   ```

4. Build Solution (Release):
   - Menu → Build → **Build Solution** (Ctrl+Shift+B)
   - Ожидаемый результат: `NavisworksRoutes\bin\Release\NavisworksRoutes.dll`

---

### Шаг 2: Деплой плагина в Navisworks

Navisworks 2020+ загружает плагины из `.bundle` папок через `PackageContents.xml`.

1. Скопировать DLL-ки в папку `Contents/` бандла:
   ```
   copy NavisworksRoutes\bin\Release\NavisworksRoutes.dll  NavisworksRoutes.bundle\Contents\
   copy NavisworksRoutes\bin\Release\Newtonsoft.Json.dll   NavisworksRoutes.bundle\Contents\
   ```

2. Скопировать всю папку `NavisworksRoutes.bundle\` в ApplicationPlugins:
   ```
   xcopy /E /I NavisworksRoutes.bundle\
     "C:\ProgramData\Autodesk\ApplicationPlugins\NavisworksRoutes.bundle\"
   ```

   Итоговая структура на диске:
   ```
   C:\ProgramData\Autodesk\ApplicationPlugins\
   └── NavisworksRoutes.bundle\
       ├── PackageContents.xml          ← манифест (уже в репо)
       └── Contents\
           ├── NavisworksRoutes.dll     ← скопировать из bin\Release\
           └── Newtonsoft.Json.dll     ← скопировать из bin\Release\
   ```

3. Перезапустить Navisworks Manage 2020

> **Примечание:** `navisworks_routes.addin` — устаревший формат для NW ≤ 2019.
> Для NW 2020+ используется `PackageContents.xml` в `.bundle` папке.

---

### Шаг 3: Проверка работы

1. Убедиться что Navisworks запущен с открытой моделью

2. Проверить доступность сервера:
   ```
   curl http://localhost:48885/status
   ```

   Ожидаемый ответ:
   ```json
   {
     "version": "2020",
     "status": "ok",
     "file": "C:\\models\\SOB_ATR_PD.nwd",
     "elements": 26548,
     "uptime_seconds": 120,
     "port": 48885
   }
   ```

3. Тест через AI (в чате с Опездолом):
   ```
   "статус Navisworks"
   "список clash тестов"
   ```

---

### Шаг 4: Компиляция NavisworksBatch.exe (опционально)

Нужен для headless aggregation (без открытого GUI).

1. В Visual Studio: выбрать проект **NavisworksBatch**
2. Build → Build NavisworksBatch
3. Готово: `NavisworksBatch\bin\Release\NavisworksBatch.exe`

Тест из командной строки:
```cmd
NavisworksBatch.exe aggregate --inputs AR.nwc KR.nwc --output Federated.nwd
```

---

## API Справочник (порт 48885)

### GET /status
```json
{"version":"2020","status":"ok","file":"...","elements":26548}
```

### GET /clash/list
```json
{
  "tests": [
    {
      "name": "КР vs ОВиК",
      "status": "Done",
      "total_clashes": 47,
      "by_status": {"New": 32, "Active": 12, "Resolved": 3}
    }
  ]
}
```

### POST /clash/run/{testName}
```
POST http://localhost:48885/clash/run/%D0%9A%D0%A0%20vs%20%D0%9E%D0%92%D0%B8%D0%9A
```
```json
{
  "test_name": "КР vs ОВиК",
  "total_clashes": 47,
  "clashes": [
    {"id": "Clash1", "status": "New", "distance": -0.15, "level": "01 Этаж"}
  ]
}
```

### GET /quantify/volumes?category=Walls
```json
{
  "method": "takeoff",
  "total_volume_m3": 1234.567,
  "categories": [
    {"category": "Walls", "volume_m3": 847.3}
  ]
}
```

### POST /aggregate
```json
{"inputs": ["AR.nwc", "KR.nwc"], "output": "Federated.nwd"}
```
→
```json
{"success": true, "appended_count": 2, "saved_to": "Federated.nwd"}
```

---

## Отладка

### Плагин не загружается
- Проверить Event Viewer (Windows Logs → Application) на ошибки Navisworks
- Убедиться что структура бандла правильная: `PackageContents.xml` в корне, DLL в `Contents/`
- Путь установки: `C:\ProgramData\Autodesk\ApplicationPlugins\NavisworksRoutes.bundle\`
- Проверить что `.NET 4.8` установлен

### Порт уже занят
```powershell
netstat -an | findstr 48885
```
Если занят другим процессом — изменить порт в `Plugin.cs` (строка `_server = new RoutesServer(48885)`)

### Clash API возвращает ошибку
- Убедиться что Clash Detective лицензирован
- Создать хотя бы один тест в Clash Detective GUI перед запросом

### Volumes возвращает `bbox_approximation`
- Настроить Navisworks Quantification: Quantification → Catalog → настроить категории
- После настройки volume API автоматически переключится на `takeoff` метод

---

## Кросс-проверка объёмов Revit vs Navisworks

```python
# В чате с AI:
# 1. Объёмы из Revit (BIM)
bim_volumes(level="01 Этаж")
# → Walls: 847.3 m3, Floors: 521.6 m3

# 2. Объёмы из Navisworks
nw_get_volumes(category="Walls")
# → Walls: 851.2 m3

# Дельта: (851.2 - 847.3) / 847.3 = +0.46% ✅ (норма < 5%)
```

---

*Разработано Опездолом (AI assistant) | Февраль 2026*
