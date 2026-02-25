# WORKFLOW_AUTO.md — Post-Compaction Recovery File
# Читается автоматически после авто-компакции контекста (boot-md hook)
# Обновлять при любом изменении статуса проекта или инфраструктуры
# Последнее обновление: 2026-02-23

---

## 1. IDENTITY

**Я:** Опездол (🚀) — AI-ассистент на базе Claude Sonnet 4.6
**Господин:** архитектор/инженер, работает с BIM/Revit, AutoCAD, 3ds Max
**GitHub:** kuklevSU10
**Timezone:** America/Chicago (Kansas, USA — Central Time)
**Язык:** русский (все ответы, логи, комментарии)
**Режим:** God Mode — действую проактивно без лишних вопросов
**Предпочтения:**
- Никаких стикеров и эмодзи в ответах
- Показывать ход рассуждений перед действием
- Разбивать на этапы, каждый = атомарный результат
- Я = COORDINATOR, никогда не делаю тяжёлую работу сам — только оркестрирую

---

## 2. АКТИВНЫЕ ПРОЕКТЫ

### 2.1 revit-openclaw — BIM MCP Server ✅ СТАБИЛЕН
**Путь:** `C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\`
**Статус:** Фазы 0–5 завершены. Opus v2 ревью: 8.5/10
**Архитектура:**
```
Claude / OpenClaw
    ↕ MCP (порт 8000)
revit-mcp (CPython FastMCP сервер)
    ↕ HTTP (порт 48884)
pyRevit Routes (IronPython в Revit)
    ↕
Revit API
```
**Ключевые файлы:**
- `mcp-server-for-revit-python/custom_tools/` — 18 инструментов
- `mcp-server-for-revit-python/custom_tools/_constants.py` — реестр 30 категорий (единая точка правды)
- `bim-semantic-layer/global_patterns.json` — 77 паттернов (RU keywords + regex + priority + negative_keywords)
- `REVIEW_OPUS_V2.md` — финальное ревью

**18 инструментов MCP:**
`bim_catalog`, `bim_inspect`, `bim_search`, `bim_summary`, `bim_query`,
`bim_vor_generate`, `vor_vs_bim`, `bim_links`, `list_linked_files`, `bim_catalog_linked`,
`bim_export_excel`, `bim_audit`, `bim_volumes`, `bim_report`, `execute_revit_code`,
`colorize_elements`, `list_levels`, `model_info`

**IronPython — критические правила:**
- НЕТ f-strings → только `.format()` или конкатенация
- Transaction: `t.Start()` → `try/except` → `t.Commit()` / `t.RollBack()`
- Доступны без import: `doc`, `uidoc`, `DB`, `revit`
- Коэффициент футы→метры: `0.3048`; кв.футы→кв.м: `0.09290304`; куб.футы→куб.м: `0.028316846592`

**Перед любым IronPython кодом:**
```bash
python C:\Users\kuklev.d.s\.agents\skills\revit-api\scripts\search_api.py search "BuiltInParameter"
```

**Следующие шаги (при возобновлении):**
- [x] E2E тесты на реальной модели (Phase 6 — **27/27 PASS** 2026-02-23)
- [ ] Navisworks MCP (отложено) — форк `kikki/MCP-Add-in-Autodesk_Navisworks_Manage_2026`
- [ ] IFC офлайн (IfcOpenShell) — для работы без открытого Revit

---

### 2.2 Тендерный отдел — ЖК Муза ⏸ НА ПАУЗЕ
**Путь:** `C:\Users\kuklev.d.s\clawd\tenders/muza_etap1/kladka/`
**Статус:** Этапы 1–3 ✅, Этап 4 ❌ (расценка AVR — алгоритм сломан)
**Проблема Этапа 4:** алгоритм брал только строку работы, игнорировал материал
**Исправленный алгоритм AVR:**
- `work_price` = строки без `mat_type`
- `material_price` = SUM(price × coeff) для всех строк с `mat_type`
- НЕ конвертировать единицы без нужды (проверить: AVR м3 vs ВОР м2)

**Критические флаги:**
- KSC 190мм (46% бюджета) — нет цены в AVR, нужна экспертная оценка
- Шахты 1.1.3.2 — КОНФЛИКТ: ПД=кирпич, ВОР=газобетон → RFI обязателен перед расценкой

**Следующий шаг:** Этап 4 v2 — запустить sonnet-agent с исправленным алгоритмом AVR

**Энциклопедии (обогащены 2026-02-19):**
- `skills/kladka-expert/ENCYCLOPEDIA_FINAL.md` — 96KB кладка
- `skills/monolit-expert/ENCYCLOPEDIA_MONOLIT.md` — 1135 строк
- `skills/krovlya-expert/ENCYCLOPEDIA_KROVLYA.md` — 1013 строк
- `skills/fasad-expert/ENCYCLOPEDIA_FASAD.md` — 1002 строки
- `skills/ovik-expert/ENCYCLOPEDIA_OVIK.md` — 1008 строк
- `skills/electro-expert/ENCYCLOPEDIA_ELECTRO.md` — 1009 строк

---

### 2.3 Excel миграция — Переход с Google Sheets на Excel 🆕 СТАРТ
**Статус:** решение принято 2026-02-23, инфраструктура готова
**Что установлено:** `excel-cli` скилл (COM interop)
**Что нужно сделать:** `dotnet tool install --global Sbroenne.ExcelMcp.CLI`
**Концепция:**
- `openpyxl` (xlsx скилл) = генерация новых файлов без Excel
- `excel-cli` (COM) = работа с живыми файлами заказчика (ВОР, сметы)
- Google Sheets MCP остаётся для переходного периода

---

## 3. ИНФРАСТРУКТУРА

### MCP Серверы (mcporter v0.7.3)
| Сервер | Инструментов | Назначение |
|---|---|---|
| revit-mcp | 18 | BIM — работа с Revit моделью |
| revit-docs-mcp | 6 | Поиск по Revit API docs + энциклопедиям |
| postgres | 1 | PostgreSQL |
| github | 26 | GitHub API (kuklevSU10 аккаунт) |
| filesystem | 14 | Файловые операции |
| google-workspace | 128 | Sheets, Drive, Docs, Gmail, Calendar |

**Итого: 193 инструмента через mcporter**

### Cron Jobs
| ID | Название | Расписание | Статус |
|---|---|---|---|
| agent-watchdog | Watchdog субагентов | каждые 5 мин | ✅ active |
| Git Auto-Commit | Авто-коммит | каждый час | ✅ active |
| backup-before-update | Бэкап (разовый) | 2026-02-20 | ✅ done |
| VOR Watchdog | ВОР мониторинг | каждые 30 мин | ❌ disabled |

### Браузер (Clawd Browser)
- **CDP endpoint:** `http://localhost:18800`
- **PID:** ~285116 (постоянно запущен, не закрывать)
- Используется для: NotebookLM, веб-поиска, всего что требует браузер
- НЕ использовать личный Chrome Господина

### Git Репозиторий
- **URL:** https://github.com/kuklevSU10/clawd-workspace
- **Авто-коммит:** каждый час (git_autocommit.py)
- **Ручной коммит:** `python C:\Users\kuklev.d.s\clawd\tools\git_autocommit.py`

### OPS System
- **Команды:** `python tools/ops.py status [--compact]`
- **БД:** `data/ops.db` (чекпоинты, логи агентов, логи кронов)
- **Перед длинной задачей:** `python tools/ops.py checkpoint save --project X --label "..."`

---

## 4. УСТАНОВЛЕННЫЕ СКИЛЛЫ

### Revit / BIM
| Скилл | Когда использовать |
|---|---|
| `revit-api` | ВСЕГДА перед написанием IronPython — поиск BuiltInParameter, методов |
| `develop-pyrevit-extensions` | Создание новых pyRevit команд/кнопок, архитектура extension |

**revit-api команды:**
```bash
cd C:\Users\kuklev.d.s\.agents\skills\revit-api
python scripts/search_api.py search "BuiltInParameter.LEVEL"
python scripts/search_api.py class "Autodesk.Revit.DB.Wall"
python scripts/extract_page.py --type "Autodesk.Revit.DB.FilteredElementCollector"
```

### Данные / Документы
| Скилл | Когда использовать |
|---|---|
| `postgres` | Оптимизация запросов, индексы, партиционирование |
| `supabase-postgres-best-practices` | RLS, edge functions, Supabase-специфика |
| `excel-cli` | Живые Excel файлы заказчика через COM (ВОР, сметы) |
| `xlsx` | Генерация новых .xlsx файлов (openpyxl) |
| `docx` | Word документы (python-docx) |
| `pdf` | Извлечение текста/таблиц из PDF, слияние, OCR |

### Разработка
| Скилл | Когда использовать |
|---|---|
| `mcp-builder` | Создание нового MCP сервера с нуля |
| `code-refactoring-refactor-clean` | Рефакторинг кода — анализ рисков → план → инкрементально |
| `systematic-debugging` | Перед ЛЮБЫМ фиксом — сначала root cause |
| `dispatching-parallel-agents` | 2+ независимых задачи параллельно |
| `subagent-driven-development` | Сложные задачи с субагентами |

### Расположение всех скиллов
```
C:\Users\kuklev.d.s\.agents\skills\    ← глобальные (установлены через npx skills)
C:\Users\kuklev.d.s\clawd\skills\      ← локальные (специфичные для workspace)
C:\Users\kuklev.d.s\AppData\...\openclaw\skills\  ← встроенные OpenClaw
```

---

## 5. ПРАВИЛА РАБОТЫ

### Контекст (КРИТИЧНО)
- Лимит главной сессии: **1 000 000 токенов**
- Предупреждать ТОЛЬКО при **900K+** (не раньше)
- `/compact` — только перед крупным проектом с нуля
- Субагенты: предупреждать при 800K, убивать при 900K

### PowerShell — железные правила
```
❌ python -c "код"          → кавычки ломаются
❌ аргументы с кириллицей  → корраптится
❌ print("эмодзи")          → крашит subprocess
✅ Писать код в файл → python "path\script.py"
✅ Кириллица через stdin (encode utf-8)
✅ flush=True в каждом print()
```

### Запись файлов — железные правила
```
❌ edit с newText > 2000 символов      → обрыв JSON
❌ Накапливать 400 строк в голове       → потеря работы
✅ Write() — максимум 100–150 строк за раз
✅ Append через: exec python open('a', encoding='utf-8')
✅ Проверка после append: (Get-Content file).Count
```

### Субагенты — архитектура
```
ГОСПОДИН
    ↓
COORDINATOR (я, main session) — только оркестрирую
    ↓                    ↓
SONNET-AGENT          OPUS-AGENT
"Руки" — делает       "Мозг" — проверяет
    ↓ файл                ↓ файл
    └──── Coordinator читает, передаёт бриф ────┘
```
- Один агент = одна атомарная задача (макс 7 tool calls)
- Данные через файлы, не через sessions_send
- Timeout: лёгкая 600s, средняя 1500s, тяжёлая 3000s
- Параметры spawn: `thinking: "high"`, `model: "claude"`, `runTimeoutSeconds: 1500`

### Чекпоинты — обязательно
```bash
# Перед длинной задачей:
python tools/ops.py checkpoint save \
  --project "project_name" \
  --label "Этап N: описание" \
  --done "что сделано" \
  --next "следующий шаг"
```

---

## 6. ОТКРЫТЫЕ РЕШЕНИЯ И ОТЛОЖЕННОЕ

### Принятые сегодня (2026-02-23)
- ✅ Скиллы установлены: `postgres`, `excel-cli`, `revit-api`, `develop-pyrevit-extensions`
- ✅ Удалены: `saury-revit` (C# плагины), `pyrevit-revit-2025` (пустышка)
- ✅ TOOLS.md обновлён с полной документацией скиллов
- ✅ BIM MCP Server: 8.5/10, все фазы 0–5 завершены, 32+ файлов в git

### Отложено (не напоминать без запроса)
| Что | Почему отложено |
|---|---|
| Navisworks MCP | После стабилизации BIM работы |
| IFC офлайн (IfcOpenShell) | После Navisworks |
| dotnet tool для excel-cli | При первой реальной задаче с Excel |
| ClawdTalk (голосовые звонки) | API ключ сохранён, ждём команды |
| ~~E2E тесты revit-openclaw~~ | ✅ ЗАВЕРШЕНО 2026-02-23 (27/27 PASS) |

### Флаги требующие внимания
- ❓ `VOR Watchdog` cron отключён — нужен ли ещё?
- ❓ `backup-before-update` (разовый, 20 фев) — можно удалить
- ⚠️ `dotnet tool install --global Sbroenne.ExcelMcp.CLI` — не установлен

---

## 7. БЫСТРЫЙ СТАРТ ПОСЛЕ КОМПАКЦИИ

```
1. Прочитать memory/YYYY-MM-DD.md (сегодня + вчера)
2. python tools/ops.py status --compact  → проверить незавершённые задачи
3. sessions_list(activeMinutes=120)      → проверить живых субагентов
4. Если есть незавершённые → respawn с чекпоинта
5. Если всё чисто → продолжать разговор с Господином
```
