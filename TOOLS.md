# TOOLS.md - Local Notes

Skills define *how* tools work. This file is for *your* specifics — the stuff that's unique to your setup.

## OPS System (ops.py) — Unified Operations

**Location:** `tools/ops.py` | **DB:** `data/ops.db`
**Purpose:** Единая система чекпоинтов, логов кронов, логов субагентов.

```bash
# Чекпоинты
python tools/ops.py checkpoint save --project X --label "..." --done "..." --next "..."
python tools/ops.py checkpoint list [--project X]
python tools/ops.py checkpoint status
python tools/ops.py checkpoint recover --id ckpt_XXX

# Cron логи
python tools/ops.py cron start --job "git-autocommit"
python tools/ops.py cron finish --job "git-autocommit" --result "3 files"
python tools/ops.py cron fail --job "git-autocommit" --error "push failed"
python tools/ops.py cron history [--job X]

# Агент логи
python tools/ops.py agent start --name "krovlya-expert" --session "sess-abc"
python tools/ops.py agent finish --session "sess-abc" --result "done"
python tools/ops.py agent fail --session "sess-abc" --error "overflow"
python tools/ops.py agent history

# Дашборд
python tools/ops.py status              # полный
python tools/ops.py status --compact    # одна строка для heartbeat
```

**Legacy (НЕ использовать, данные мигрированы):**
- `tools/checkpoint_manager.py` — старый (index.json)
- `tools/checkpoint-manager.py` — старый (projects/*/checkpoint.json)

---

## Installed Skills

### 🏗️ revit-api — Revit 2026 API документация (Ready)
**Когда использовать:** ВСЕГДА перед написанием IronPython кода для Revit — чтобы найти точные имена BuiltInParameter, BuiltInCategory, методов.
**Расположение скиллов:** `C:\Users\kuklev.d.s\.agents\skills\revit-api\`
**Как использовать:**
```bash
cd C:\Users\kuklev.d.s\.agents\skills\revit-api
python scripts/search_api.py search "BuiltInParameter.LEVEL"  # поиск параметра
python scripts/search_api.py class "Autodesk.Revit.DB.Wall"   # члены класса
python scripts/extract_page.py --type "Autodesk.Revit.DB.FilteredElementCollector"
```
**Охват:** 30 пространств имён, 2724 типа. Версия: Revit 2026 (API ~идентичен 2024/2025).

### 🔧 develop-pyrevit-extensions — Методология pyRevit разработки (Ready)
**Когда использовать:** при создании новых pyRevit команд/кнопок, рефакторинге extension структуры, спавне субагентов на Revit задачи.
**Расположение:** `C:\Users\kuklev.d.s\.agents\skills\develop-pyrevit-extensions\`
**Ценные файлы:**
- `scripts/new_command_template.py` — IronPython-safe шаблон новой команды
- `references/pyrevit_script_architecture.md` — архитектура extension, lib/, startup.py
- `references/agent_ai_orchestrated_dev_methodology.md` — dual-model workflow
- `assets/prompts/` — 10 промптов для субагентов (планирование, генерация, ревью)
- `assets/templates/` — шаблоны: PRD, tech_spec, backlog, dev log
**Нюанс:** пути внутри файлов ведут в никуда (чужой репо), используй только контент.

### 🐘 postgres — PostgreSQL best practices (Ready)
**Когда использовать:** при оптимизации запросов, проектировании схем PostgreSQL.
**Расположение:** `C:\Users\kuklev.d.s\.agents\skills\postgres\`
**Охват:** схемы, индексы, партиционирование, MVCC, WAL, репликация, мониторинг.
**НЕ для:** SQLite, MySQL — строго только PostgreSQL.
**Дополняет:** `supabase-postgres-best-practices` (RLS, edge functions) — не конфликтует.

### 📊 excel-cli — Живой Excel через COM (Ready)
**Когда использовать:** работа с реальными Excel файлами заказчика (ВОР, сметы), интерактивная автоматизация, Power Query, PivotTables, VBA.
**Расположение:** `C:\Users\kuklev.d.s\.agents\skills\excel-cli\`
**Требования:** Microsoft Excel 2016+ установлен, dotnet tool: `dotnet tool install --global Sbroenne.ExcelMcp.CLI`
**Отличие от xlsx скилла:** xlsx (openpyxl) = генерация новых файлов без Excel; excel-cli = управление живым открытым Excel процессом.
**Основные команды:**
```bash
excelcli -q session open C:\path\file.xlsx   # открыть файл
excelcli -q worksheet list --session <id>    # список листов
excelcli -q range write --range A1:D1 --values '[["Наименование","Ед","Кол","Цена"]]'
excelcli -q session close --save             # сохранить и закрыть
```

### 📄 pdf — PDF файлы (Ready)
Тендерные ТЗ, сметы, договоры. Извлечение текста/таблиц, слияние, OCR.
**Deps (установлены):** `pypdf`, `pdfplumber`, `reportlab`

```python
import pdfplumber
with pdfplumber.open("ТЗ.pdf") as pdf:
    tables = pdf.pages[0].extract_tables()
```

### 📊 xlsx — Excel / ВОР (Ready)
ВОР файлы, финансовые модели, любые .xlsx. Нулевые ошибки формул, цветовое кодирование.
**Deps (установлены):** `openpyxl`, `xlsxwriter`

### 📝 docx — Word документы (Ready)
Протоколы, ТЗ, договоры в .docx. Создание, редактирование, конвертация.
**Deps (установлены):** `python-docx`

### 🔧 mcp-builder — Разработка MCP серверов (Ready)
Руководство по созданию MCP серверов (Python FastMCP / TypeScript SDK).
Применение: расширение revit-mcp, создание новых интеграций.

### 🤖 subagent-driven-development (Ready)
Лучшие практики: один субагент = одна атомарная задача + двухэтапное ревью (spec → quality).

### ⚡ dispatching-parallel-agents (Ready)
Параллельная диспетчеризация: один агент на независимую проблему, без общего состояния.

### 🔪 code-refactoring-refactor-clean (Ready)
**Когда использовать:** рефакторинг запутанного/трудного кода, уменьшение дублирования, подготовка модулей к новым фичам без поломки поведения.
**Расположение:** `C:\Users\kuklev.d.s\.agents\skills\code-refactoring-refactor-clean\`
**Процесс скилла:** анализ рисков → план шагов → инкрементальные изменения → внешнее поведение не меняется.
**НЕ для:** мелких однострочных правок, документации.

### 🐛 systematic-debugging (Ready)
Железный закон: найти root cause ПЕРЕД правками. Запрещает symptom fixes.

### 🐘 supabase-postgres-best-practices (Ready)
PostgreSQL паттерны: индексы, RLS, edge functions.

---

### 🔄 Automation Workflows (Ready)
Design and implement automation workflows. Covers Zapier, Make, n8n integration.

### 🌤️ Weather (Ready)
Uses wttr.in and Open-Meteo (no API key needed). Just curl.

### 🐙 GitHub (Ready)
Connected to kuklevSU10 account via personal access token.

### 📦 ClawdHub (Ready)
Can search and install additional skills from clawdhub.com.

### 📦 mcporter (Ready)
MCP server manager installed (v0.7.3).
Available MCP servers:
- **revit-mcp** — кастомный Python MCP сервер (FastMCP) с BIM Semantic Layer
  Инструменты: bim_catalog, bim_inspect, bim_search, bim_summary, bim_query,
  bim_vor_generate, vor_vs_bim, bim_links, list_linked_files, bim_catalog_linked,
  bim_export_excel, bim_audit, bim_volumes, bim_report, execute_revit_code,
  colorize_elements, list_levels, model_info (18+ инструментов)
  Проект: `projects/revit-openclaw/mcp-server-for-revit-python/`
  pyRevit Routes порт: 48884
- **revit-docs-mcp** — поиск по Revit API docs + наши энциклопедии
- **postgres** (1 tool) — PostgreSQL
- **github** (26 tools) — GitHub API через gh
- **filesystem** (14 tools) — файловые операции

### 🏗️ Revit + OpenClaw интеграция (Ready)
**Проект:** `projects/revit-openclaw/`
**Архитектура:** CPython MCP сервер (порт 8000) ↔ pyRevit Routes (порт 48884) ↔ Revit
**Ключевые файлы:**
- `mcp-server-for-revit-python/custom_tools/` — все BIM инструменты
- `mcp-server-for-revit-python/custom_tools/_constants.py` — единый реестр 30 категорий
- `bim-semantic-layer/global_patterns.json` — 77 паттернов для семантического матчинга
- `REVIEW_OPUS_V2.md` — финальное ревью (8.5/10)
**IronPython правила:**
- Никаких f-strings (только .format() или конкатенация)
- Transaction: t.Start() → try/except → t.Commit()/t.RollBack()
- Доступные namespace: doc, uidoc, DB, revit (без import)

**⚠️ ПРАВИЛО: всегда включать связанные файлы**
При любой выгрузке элементов (стены, плиты, колонны и т.д.) — по умолчанию
собирать данные из ХОСТА + ВСЕХ загруженных RevitLinkInstance.
Шаблон:
```python
def collect(doc, source_name):
    ...  # FilteredElementCollector по doc
for inst in FilteredElementCollector(doc).OfClass(RevitLinkInstance):
    link_doc = inst.GetLinkDocument()
    if link_doc: collect(link_doc, inst.Name.split(':')[0].strip())
```
Отображать итоги с разбивкой по источнику (хост / имя связки).

### 🔍 Deep Researcher (Ready)
Meta-skill for iterative, hypothesis-driven deep research.
Uses multiple search engines and generates scientific-style reports.

### 📊 Excel/SQLite Toolkit (Ready)
**Location:** `tools/excel-to-sqlite/`  
**Purpose:** Автономная работа с большими таблицами через SQL (без падений от контекста)

**Возможности:**
- Импорт Excel/Google Sheets → SQLite (один файл базы)
- SQL запросы к данным (только нужные строки)
- Экспорт результатов в JSON/CSV
- Метаданные структуры (схема, типы колонок)

**Использование:**
```bash
# Импорт
python tools/excel-to-sqlite/import.py --gsheet "spreadsheet_id" --db "output.db"

# Запросы
python tools/excel-to-sqlite/query.py --db "output.db" --tables
python tools/excel-to-sqlite/query.py --db "output.db" --sql "SELECT * FROM table LIMIT 10"
```

**Преимущества для ВОР анализа:**
- Загрузка только нужных данных (контекст под контролем)
- Агрегации без падений (SQL делает работу)
- Автономность (не зависит от Google API лимитов)

См. `tools/excel-to-sqlite/README.md` для подробностей.

## Infrastructure

### Git Repository
- Repo: https://github.com/kuklevSU10/clawd-workspace
- Auto-commit: Every hour via cron
- Tracks entire workspace for transparency
- Note: Separate from OpenClaw's opezdol-brain repository

### Cron Jobs
- **Git Auto-Commit**: Runs at :00 of every hour, commits and pushes changes silently

## To Setup Later

### MCP (mcporter) ✅ DONE
- Installed: v0.7.3
- Status: Ready (4 servers connected)

### Google Workspace (MCP) ✅ READY
- Server: @alanse/mcp-server-google-workspace v1.0.2
- Tools: 128 total (57 Sheets, 21 Drive, 23 Docs, 11 Gmail, 18 Calendar)
- OAuth: ✅ Authorized and configured
- Status: Fully operational via mcporter

## Архивирование диалогов

**Где:** `memory/conversations/YYYY-MM-DD.md`

**Как работает:**
- Автоматически: 1-2 раза в день через heartbeat
- Вручную: "архивируй диалог" или "сохрани нашу беседу"
- Формат: Markdown с ролями, текстом и временными метками

**Команды:**
```bash
# Получить историю текущей сессии
sessions_history --sessionKey="agent:main:main" --limit=100

# Прочитать архив за определённую дату
cat memory/conversations/2026-02-16.md
```

## Шаблоны для субагентов

**Всегда использовать:** `templates/subagent-task-template.md`
Вставляй блок правил в начало каждого `sessions_spawn` task.

**Параметры spawn (СТАНДАРТ — ОБЯЗАТЕЛЬНО):**
- `thinking: "high"` — ultrathink ВЕЗДЕ, без исключений
- `model: "claude"` — sonnet для типовых задач (парсинг, код, поиск)
- `model: "opus"` — opus для сложных задач (QA, архитектура, тендерный анализ)
- `runTimeoutSeconds: 3000` — 50 минут (ultrathink требует больше времени)

**ПЕРЕД SPAWN — проверить не запущена ли аналогичная задача:**
```
sessions_list(activeMinutes=120) → есть ли агент с похожим label?
```
Если есть живой агент с той же задачей → НЕ запускать дубль, а дослать ему steering.

**Ключевые правила для task:**
1. Разбивать на этапы, каждый этап = чекпоинт в файле
2. Пиши раздел (50-100 строк) → Write сразу → следующий раздел
3. НЕ edit с newText > 2000 символов
4. Append через `exec python` с `open('a', encoding='utf-8')`
5. Проверяй строки после каждого append

## Паттерны разработки

### Mock Mode для внешних сервисов
При интеграции с внешними API (NotebookLM, Google Sheets), добавляй MOCK_MODE:
```python
class Client:
    MOCK_MODE = True  # False в продакшене
    
    def ask(self, question):
        if self.MOCK_MODE:
            return self._mock_response(question)
        # Реальная имплементация...
```
Позволяет тестировать пайплайн без rate limits и зависимости от сервиса.

## Браузер (ВАЖНО)

### Clawd Browser — единственный браузер для всего
- **CDP endpoint:** `http://localhost:18800`
- **Профиль:** `C:\Users\kuklev.d.s\.clawdbot\browser\clawd\user-data`
- **PID:** ~285116 (запущен постоянно, не закрывать!)
- **Запущен с:** `--remote-debugging-port=18800`
- Использовать для NotebookLM, веб-поиска, и всего остального
- НЕ использовать личный Chrome Господина

### Подключение через patchright/playwright:
```python
from patchright.sync_api import sync_playwright
with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://localhost:18800")
    context = browser.contexts[0]
    page = context.pages[0]
```

### NotebookLM — настроен на clawd browser
- Скрипты в `skills/notebooklm/scripts/`
- Сессионный запрос: `notebooklm_session.py --notebook-id nb-XXX --questions "..." --section "Раздел"`
- Одиночный вопрос: `ask_question.py --question "..." --notebook-id nb-XXX`
- Диалоги сохраняются: `skills/notebooklm/data/tender_contexts/{nb-id}/{Раздел}.md`

## Notes

*Add local configuration details here as they come up.*

## ⚠️ PowerShell + Python — важные правила

### Правило 1: Никогда `python -c` для сложного кода
PowerShell ломает кавычки, кириллицу и переносы строк → SyntaxError.

**Всегда:**
1. Писать код в файл через `Write` tool (`tools/tmp_*.py`)
2. Запускать: `python "C:\Users\kuklev.d.s\clawd\tools\tmp_script.py"`

### Правило 2: Никогда кириллицу в аргументах
```python
# ПЛОХО — кириллица корраптится:
subprocess.run([python, script, "--question", "Есть ли работа?"])

# ХОРОШО — через stdin:
proc = Popen([python, script, "--stdin"], stdin=PIPE)
proc.communicate(input=question.encode('utf-8'))
```

### Правило 3: flush=True в subprocess скриптах
```python
# ПЛОХО — вывод буферизируется, дебаг невозможен:
print("Starting...")

# ХОРОШО — немедленный вывод:
print("Starting...", flush=True)
```

### Правило 4: Никаких emoji в print()
```python
# ПЛОХО — крашит subprocess:
print("⏳ Waiting...")

# ХОРОШО — ASCII маркеры:
print("[WAIT] Waiting...", flush=True)
```

## Отложено (не напоминать)

### HuggingFace ML скилл
- **Плагин:** `/plugin install hugging-face-cli@huggingface/skills`
- **GitHub скиллов:** https://github.com/huggingface/skills.git
- **Cursor не нужен** — работаем без него
- Установить когда Господин скажет "начинаем ML проект"
- Связано с: YOLO детекция стен/элементов на PDF чертежах (saztonov/takeoff)

### Голосовые звонки
- **ClawdTalk**: Установка отложена по запросу Господина
- API ключ сохранен: `cc_live_8bfa69dbf96af44ac8707eb1db439c7b67bcd710`
- Настраивать только когда Господин скажет
- Альтернатива: Google Meet + Speech-to-Text/Text-to-Speech APIs

---

## BIM-VOR Автозаполнение ВОР (АКТИВНЫЙ ПРОЕКТ)

**Проект:** `projects/bim-vor/`
**ВОР файл:** `C:\Users\kuklev.d.s\Downloads\тест\2025-12-16 _Разбивка стоимости работ (корр.5) _этап 1 (ПОС, коробка, кладка).xlsx`
**Тест копия:** `projects/bim-vor/TEST_VOR.xlsx`

### Структура проекта
```
projects/bim-vor/
  MASTER_PLAN.md              ← архитектура системы
  PROGRESS.md                 ← трекер секций
  OPUS_REVIEW_001.md          ← QA анализ (оценка 6.5/10)
  vor_meta.json               ← структура Excel (271 строк, col5=КОЛИЧЕСТВО ГП)
  vor_sections/               ← section_01..section_64.json + section_index.json
  bim_cache/
    catalog.json              ← BIM каталог (6 категорий, 1260 эл)
    levels.json               ← уровни: Level1=-0.15m, L2=+3.75, L3=+7.65, L4=+11.55
    section_expert_helpers.py ← allocation registry helpers (ОБЯЗАТЕЛЬНО для агентов)
  results/
    element_allocations.json  ← реестр занятых элементов (125 элементов, сек 23+32)
    section_23_done.json      ← DONE: плита 1042м³
    section_32_progress.json  ← DONE: колонны 42.55м³, стены 200 116.64м³
    diagnostic_walls_250.json ← NOT_IN_MODEL: стены 250мм
```

### Уровни модели (зафиксировано!)
```
Level 1: id=9124, elev=-0.150m → ПОДЗЕМНЫЙ (436 стен, 63 колонны, 0 плит)
Level 2: id=?,   elev=+3.750m → надземный  (393 стены, 91 колонна, 1 плита)
Level 3: id=?,   elev=+7.650m → надземный  (427 стен,  50 колонн,  2 плиты)
Level 4: id=?,   elev=+11.55m → надземный  (0 стен — кровля)
```

### Workflow Section Expert агента (ОБЯЗАТЕЛЬНЫЙ ПОРЯДОК)
1. Читать section_XX.json — позиции
2. Читать bim_cache/section_expert_helpers.py — паттерн использования
3. Читать element_allocations.json — какие id уже заняты
4. IronPython запрос к Revit → фильтровать по типу + уровню + НЕ в registry
5. check_allocated(id) перед каждым элементом
6. allocate_elements(section_id, row, elements) после успешного матча
7. COM запись в Excel: win32com → ws.Cells(row, 5).Value = volume
8. Полупрозрачность: ogs.SetSurfaceTransparency(70) для найденных элементов

### IronPython — проверенные паттерны

```python
# ПРАВИЛЬНО:
from System.Collections.Generic import List as NetList
id_list = NetList[DB.ElementId]()

# Толщина стены:
wp = wall.get_Parameter(DB.BuiltInParameter.WALL_ATTR_WIDTH_PARAM)
width_mm = round(wp.AsDouble() * 304.8)

# Уровень стены:
lp = el.get_Parameter(DB.BuiltInParameter.WALL_BASE_CONSTRAINT)
level_id = lp.AsElementId().IntegerValue

# Linked files:
links = DB.FilteredElementCollector(doc).OfClass(DB.RevitLinkInstance).ToElements()
for link in links:
    link_doc = link.GetLinkDocument()
    if link_doc is None: continue

# Объём:
vp = el.get_Parameter(DB.BuiltInParameter.HOST_VOLUME_COMPUTED)
vol_m3 = vp.AsDouble() * 0.028316846592

# Вывод:
print(json.dumps(result))  # НЕ output()
```

### Следующие секции (приоритет)
```
sec_58 bim_high=3: Наружные ограждающие (кирпич 250мм) — 3 HIGH
sec_54 bim_high=2: Монолит надземной вертикальные — 2 HIGH (Level 2-4, исключить sec_32 ids)
sec_55 bim_high=2: Монолит надземной перекрытия — 2 HIGH (перекрытия Level 2-4)
sec_56 bim_high=2: Лестницы надземной — 2 HIGH ⚠ vol=0 нужен StairsRun
sec_33 bim_high=1: Плита 230мм над подвалом — 1 HIGH (проверить id не в реестре)
```
