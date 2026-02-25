# NAVISWORKS_PLAN.md — План интеграции Navisworks

**Дата:** 2026-02-23  
**Автор:** Опездол (Coordinator) — на основе NAVISWORKS_RESEARCH.md (Opus)  
**Оценка:** 13-18 часов разработки, ~2-3 рабочих дня

---

## Архитектура

```
Navisworks ──── C# Plugin (NW Routes) ──── port 48885 ──── Python MCP ──── AI
Revit      ──── pyRevit Routes        ──── port 48884 ──── Python MCP ──── AI
                                                     ↓
                                          MCP Server (port 8000)
                                          30 BIM tools + N NW tools
```

**Ключевые принципы:**
- Плагин на C# (.NET 4.8) — аналог pyRevit Routes
- Python сторона — только HTTP клиент (requests) + MCP tool wrappers
- Headless путь (NavisworksApplication) — для batch без GUI

---

## Фаза 0: Инфраструктура — C# Plugin базис (3-4ч)

### Файлы
```
projects/revit-openclaw/navisworks-plugin/
  NavisworksRoutes.sln          — Visual Studio solution
  NavisworksRoutes/
    NavisworksRoutes.csproj     — .NET 4.8, ссылки на Navisworks DLLs
    RoutesServer.cs             — HttpListener на порту 48885
    Plugin.cs                   — IPlugin, OnLoaded/OnUnloaded
    Routes/
      StatusRoute.cs            — GET /status → version, open file, uptime
      ClashRoute.cs             — GET /clash/list, POST /clash/run
      QuantifyRoute.cs          — GET /quantify/volumes
      AggregateRoute.cs         — POST /aggregate/build
      ViewpointRoute.cs         — GET /viewpoints, POST /viewpoints/export
    navisworks_routes.addin     — плагин конфиг (загрузка в NW)
```

### .addin конфиг
```xml
<Plugin id="NW.Routes.Plugin">
  <AddInType>Plugin</AddInType>
  <Assembly>NavisworksRoutes.dll</Assembly>
  <ClassName>NavisworksRoutes.Plugin</ClassName>
  <DisplayName>NW Routes Server</DisplayName>
</Plugin>
```

### Деплой
```
NavisworksRoutes.dll + .addin → 
  C:\ProgramData\Autodesk\ApplicationPlugins\NavisworksRoutes.bundle\
```

### Тест
```python
import requests
r = requests.get("http://localhost:48885/status", timeout=5)
print(r.json())  # {"version": "2020", "file": "...", "status": "ok"}
```

---

## Фаза 1: MCP Tools Python side (2-3ч)

### Файлы
```
mcp-server-for-revit-python/custom_tools/
  navisworks_status.py    — get_navisworks_status()
  navisworks_clash.py     — nw_get_clashes(), nw_run_clash()
  navisworks_volumes.py   — nw_get_volumes()
  navisworks_aggregate.py — nw_aggregate_models()
  _navisworks_client.py   — _nw_call(route, method, data) HTTP helper
```

### _navisworks_client.py
```python
NW_BASE = "http://localhost:48885"

def _nw_call(route: str, method: str = "GET", data: dict = None) -> dict:
    import requests
    try:
        if method == "GET":
            r = requests.get(f"{NW_BASE}{route}", timeout=30)
        else:
            r = requests.post(f"{NW_BASE}{route}", json=data, timeout=60)
        r.raise_for_status()
        return r.json()
    except requests.ConnectionError:
        return {"error": "Navisworks не запущен или плагин не загружен"}
    except Exception as e:
        return {"error": str(e)}
```

### Регистрация в main.py
```python
from custom_tools.navisworks_status import get_navisworks_status
from custom_tools.navisworks_clash import nw_get_clashes, nw_run_clash
from custom_tools.navisworks_volumes import nw_get_volumes
from custom_tools.navisworks_aggregate import nw_aggregate_models
```

---

## Фаза 2: Headless Aggregation — NavisworksApplication (2ч)

Работает БЕЗ GUI через `NavisworksApplication` из Automation.dll.
Строим отдельный C# console tool для batch-операций:

```
projects/revit-openclaw/navisworks-plugin/
  NavisworksBatch/
    NavisworksBatch.csproj  — Console App, .NET 4.8
    Program.cs              — argv: aggregate/export/clash
    Aggregator.cs           — AppendFile() + SaveFile()
```

Вызов из Python:
```python
import subprocess
result = subprocess.run([
    r"C:\...\NavisworksBatch.exe",
    "aggregate",
    "--inputs", "AR.nwc", "KR.nwc", "OV.nwc",
    "--output", "Federated.nwd"
], capture_output=True, text=True, timeout=120)
```

---

## Фаза 3: Clash Detection (3-4ч)

MCP инструменты:
- `nw_list_clash_tests()` — список тестов с их статусами
- `nw_run_clash_test(test_name)` — запустить тест, вернуть результаты
- `nw_get_clash_results(test_name, status_filter)` — фильтр по New/Active/Resolved

Выход:
```json
{
  "test_name": "КР vs ОВиК",
  "total_clashes": 47,
  "by_status": {"New": 32, "Active": 12, "Resolved": 3},
  "critical": [
    {"id": "C1", "description": "Балка vs воздуховод", "distance": -0.15, "level": "01 Этаж"}
  ]
}
```

---

## Фаза 4: Quantification / объёмы (3-4ч)

MCP инструменты:
- `nw_get_volumes(category_filter)` — объёмы по категориям
- `nw_compare_bim_vs_nw(level)` — сравнение с bim_volumes ±5%

Проверка качества:
```
bim_volumes(level="01 Этаж") vs nw_get_volumes(level="01 Этаж"):
  Walls: BIM=847.3м3, NW=851.2м3, delta=+0.46%  ✅
  Floors: BIM=521.6м3, NW=498.3м3, delta=-4.47%  ✅ (в пределах 5%)
```

---

## Что требует участия Господина

| Шаг | Что нужно | Почему |
|-----|-----------|--------|
| Компиляция C# | Visual Studio 2022 — открыть .sln, Build | AI не может компилировать C# |
| Деплой плагина | Скопировать .bundle в ProgramData | Нужны права + перезапуск NW |
| Тест на реальной модели | Открыть SOB_ATR_PD файл, проверить /clash | Только Господин знает NWD |
| Настройка Clash Tests | В NW GUI создать тест "КР vs ОВиК" | Нужен GUI |

---

## Приоритет реализации (ценность/сложность)

| Инструмент | Ценность | Сложность | Рекомендация |
|------------|----------|-----------|--------------|
| Model Aggregation (headless) | Высокая | Низкая (2ч) | ПЕРВЫЙ |
| Clash Detection | Очень высокая | Средняя (4ч) | ВТОРОЙ |
| Status/Health check | Базовая | Низкая (1ч) | С первым |
| Quantification | Высокая | Высокая (4ч) | ТРЕТИЙ |
| Viewpoints/Export | Средняя | Средняя (3ч) | По запросу |

---

## Следующий шаг

Агент-имплементатор должен:
1. Создать Visual Studio solution (NavisworksRoutes.sln)
2. Написать C# код плагина (RoutesServer + 5 routes)
3. Написать .addin конфиг + инструкцию по деплою
4. Написать Python MCP tools (5 файлов)
5. Написать README_NAVISWORKS.md с инструкцией компиляции

**AI пишет C# код, Господин компилирует и деплоит в Visual Studio.**
