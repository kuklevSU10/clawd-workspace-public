# MASTER PLAN: Revit + OpenClaw Integration

> **Версия:** 1.0 | **Дата:** 2026-02-22 | **Статус:** Approved  
> **Автор:** Architecture Agent (Opus) | **Утвердил:** Господин  
> **Файл:** `projects/revit-openclaw/MASTER_PLAN.md`

---

## Методология выполнения (Adaptive Phases)

Каждый агент, читающий этот план, ОБЯЗАН следовать этим правилам:

### Принцип "Adaptive Phases"

После КАЖДОЙ фазы выполняется цикл:

```
1. СТОП — не переходить к следующей фазе автоматически
2. ПРОВЕРИТЬ результат фазы (тесты, ручная проверка)
3. ОЦЕНИТЬ: план дальнейших фаз всё ещё актуален?
4. Если ДА → идём дальше
5. Если НЕТ → документировать ЧТО изменилось, ПОЧЕМУ → обновить план → идти дальше
6. Если БЛОКЕР → записать проблему + 2-3 решения → выбрать лучшее → продолжить
7. НИКОГДА не идти дальше с "костылём" — сначала починить, потом шагать
```

### Go/No-Go Gate

Каждая фаза заканчивается Gate — набором КОНКРЕТНЫХ критериев.
Если хотя бы один критерий НЕ выполнен → СТОП → разбираемся → НЕ переходим.

### Документирование

- После каждого шага: обновить `PROGRESS.md` (`[ ]` → `[x]`)
- После каждой фазы: записать Adaptive Review в `PROGRESS.md`
- Блокеры: записать в `BLOCKERS.md` с датой, описанием, решениями
- Каждое решение (выбор из альтернатив): записать в `DECISIONS_LOG.md`

### Quality Gates

Перед сдачей любой работы два вопроса:
1. "Would a senior engineer approve this?" — если нет, доработай
2. "Knowing everything I know now, is this the elegant solution?" — если нет, переделай

### Правила для агентов

| Агент | Роль | Когда использовать |
|-------|------|-------------------|
| **Coordinator** | Оркестрация, Go/No-Go решения | Всегда (main session) |
| **Opus** | Архитектура, revit-docs-mcp, сложные интеграции | Фазы 2, 3, 4 (сложные задачи) |
| **Sonnet** | Форк, настройка, тесты, embeddings, рутина | Фазы 0, 1, 5, 6 (исполнение) |

---

## Обзор проекта

### Цель

Интегрировать Autodesk Revit с OpenClaw для:
1. **Чтения данных из BIM модели** через естественный язык (Telegram)
2. **Тендерной расценки:** объёмы из BIM → ВОР → Google Sheets
3. **Верификации ВОР заказчика** через BIM модель
4. **Генерации кода** для Revit API с опорой на документацию (RAG)

### Компоненты

```
┌─────────────────────────────────────────────────────────────────────┐
│                    OpenClaw + mcporter                               │
│                                                                      │
│  ┌──────────────────┐    ┌──────────────────┐   ┌────────────────┐ │
│  │ revit-mcp-python  │    │ revit-docs-mcp   │   │ Google Sheets  │ │
│  │ (форк, 12+ tools) │    │ (наш, 6+ tools)  │   │ (128 tools)    │ │
│  │ + наши tender     │    │ docs + blog +    │   │ уже работает   │ │
│  │   tools           │    │ SDK + encyclop.  │   │                │ │
│  └────────┬─────────┘    └──────────────────┘   └────────────────┘ │
│           │ HTTP :48884                                              │
│  ┌────────┴─────────┐                                               │
│  │ pyRevit Routes    │                                               │
│  │ (IronPython)      │                                               │
│  └────────┬─────────┘                                               │
│           │ Revit API (Main Thread)                                  │
│  ┌────────┴──────────────────────┐                                  │
│  │     Autodesk Revit 2023       │                                  │
│  └───────────────────────────────┘                                  │
└─────────────────────────────────────────────────────────────────────┘
```

### Ожидаемый результат

| Уровень | Что работает |
|---------|-------------|
| **MVP** | AI запрашивает данные из Revit через Telegram (статус, уровни, элементы) |
| **Целевой** | Полный тендерный цикл: BIM → объёмы → ВОР → Google Sheets + верификация |
| **Максимальный** | + docs MCP с RAG + аудит модели + code_exec с документацией |


---

## Предусловия

### Что уже есть (проверено)
- [x] Windows 10, тот же комп что OpenClaw
- [x] Python 3.10+ (`python --version`)
- [x] Node.js 24 (`node --version`)
- [x] mcporter v0.7.3 работает (google-workspace 128 tools, github 26 tools)
- [x] OpenAI API ключ есть (для embeddings, ~$1)
- [x] Revit 2023 установлен

### Что нужно установить / проверить
- [ ] pyRevit (NOT installed — нужно ставить)
- [ ] pyRevit Routes Server включён (порт 48884)
- [ ] Git fork mcp-server-for-revit-python
- [ ] uv менеджер пакетов (`pip install uv`)

### Go/No-Go критерии старта
1. Revit 2023 запускается и открывает проект — **проверить вручную**
2. Python 3.10+ доступен из PowerShell — `python --version`
3. mcporter отвечает — `npx mcporter list`
4. Интернет работает (для git clone, pip install)

---

## ФАЗА 0: Подготовка окружения (30-60 мин)

**Агент:** Sonnet | **Время:** 30-60 минут | **Зависимости:** нет

### 0.1 Установка pyRevit (15-20 мин)

**Шаг 1:** Скачать pyRevit CLI installer:
```powershell
# Вариант A: через winget (предпочтительный)
winget install pyrevitlabs.pyrevit

# Вариант B: скачать MSI с GitHub
# https://github.com/pyrevitlabs/pyRevit/releases/latest
# Файл: pyRevit_CLI_X.X.X.X_signed.exe (или MSI)
# Запустить installer, путь по умолчанию: C:\Program Files\pyRevit CLI\
```

**Шаг 2:** Установить pyRevit расширение в Revit:
```powershell
# Проверить что pyrevit CLI доступен
pyrevit --version
# Ожидаем: pyRevit CLI X.X.X.X

# Установить pyRevit в Revit 2023
pyrevit attach master 2023 --installed
# Это создаёт загрузчик в %APPDATA%\Autodesk\Revit\Addins\2023\

# Перезапустить Revit 2023
# После запуска должна появиться вкладка "pyRevit" на ленте
```

**Шаг 3:** Проверить установку:
```powershell
pyrevit env
# Ожидаем: Registered Clones, Attached Revit versions: 2023
```

**Что может пойти не так:**
| Проблема | Решение |
|----------|---------|
| `pyrevit` не найден после установки | Добавить в PATH: `C:\Program Files\pyRevit CLI\` |
| `pyrevit attach` не видит Revit 2023 | Проверить: `pyrevit revits` — версия должна быть в списке |
| Вкладка pyRevit не появилась в Revit | Закрыть ВСЕ окна Revit, запустить заново. Проверить: `%APPDATA%\Autodesk\Revit\Addins\2023\pyRevit*.addin` |
| Конфликт с другими плагинами | Временно отключить другие плагины через Revit → Add-Ins |

### 0.2 Включение pyRevit Routes Server (5-10 мин)

**Шаг 1:** В Revit → вкладка pyRevit → Settings (шестерёнка):
```
Routes Server → Enable → Port: 48884
Перезагрузить pyRevit (кнопка Reload)
```

**Шаг 2:** Проверить из PowerShell:
```powershell
# Revit ДОЛЖЕН быть запущен с открытым проектом!
curl http://localhost:48884/api/v1/revit/status
# Ожидаем: JSON с информацией о Revit

# Если curl нет:
Invoke-WebRequest -Uri "http://localhost:48884/api/v1/revit/status" | Select-Object -ExpandProperty Content
```

**Что может пойти не так:**
| Проблема | Решение |
|----------|---------|
| Порт 48884 не отвечает | 1) Проверить что Revit запущен 2) pyRevit → Settings → Routes → Enable → Reload |
| "Routes" нет в Settings | Версия pyRevit слишком старая. Нужна >= 4.8.16. Обновить: `pyrevit update` |
| Порт 48884 занят | Сменить порт в Settings → Routes → Port. Запомнить новый порт! |
| Firewall блокирует | Разрешить pyRevit/Revit в Windows Firewall (localhost обычно не блокируется) |

### 0.3 Установка uv (менеджер пакетов Python)

```powershell
pip install uv
uv --version
# Ожидаем: uv X.X.X
```

### 0.4 Go/No-Go Gate (Фаза 0)

| # | Критерий | Как проверить | Обязательно? |
|---|----------|---------------|-------------|
| 1 | pyRevit установлен | `pyrevit --version` → версия | ✅ ДА |
| 2 | pyRevit в Revit 2023 | Вкладка "pyRevit" на ленте Revit | ✅ ДА |
| 3 | Routes Server отвечает | `curl localhost:48884` → JSON | ✅ ДА |
| 4 | uv установлен | `uv --version` → версия | ✅ ДА |

**Если Routes НЕ отвечает — План Б:**
1. Проверить версию pyRevit (`pyrevit --version`). Нужна >= 4.8.16
2. Если старая → `pyrevit update` → перезапустить Revit
3. Если Routes отсутствует в настройках → скачать последний nightly build
4. Если ничего не помогает → СТОП → записать в BLOCKERS.md → эскалация Господину



---

## ФАЗА 1: Подключение revit-mcp-python (2-4 часа)

**Агент:** Sonnet | **Время:** 2-4 часа | **Зависимости:** Фаза 0 пройдена

### 1.1 Форк репозитория (15 мин)

```powershell
cd C:\Users\kuklev.d.s\clawd\projects\revit-openclaw

# Форк через GitHub CLI (или через web UI github.com)
gh repo fork mcp-servers-for-revit/mcp-server-for-revit-python --clone --remote

# Переименовать папку (опционально)
# Результат: projects/revit-openclaw/mcp-server-for-revit-python/

cd mcp-server-for-revit-python
```

**Структура для наших tools (отдельно от upstream):**
```
mcp-server-for-revit-python/
├── tools/               # ← upstream tools (НЕ трогаем)
├── custom_tools/        # ← НАШИ tools (тендерные, аудит)
│   ├── __init__.py
│   ├── bim_query.py
│   ├── bim_volumes.py
│   ├── bim_to_vor.py
│   ├── vor_vs_bim.py
│   ├── bim_audit.py
│   └── bim_report.py
├── custom_routes/       # ← НАШИ pyRevit routes
│   └── (добавляем позже в Фазе 4)
├── .gitignore
├── README.md            # ← наш README поверх upstream
└── upstream-sync.sh     # ← скрипт синхронизации
```

**Добавить upstream remote:**
```powershell
git remote add upstream https://github.com/mcp-servers-for-revit/mcp-server-for-revit-python.git
git remote -v
# origin    https://github.com/kuklevSU10/mcp-server-for-revit-python.git (fetch)
# upstream  https://github.com/mcp-servers-for-revit/mcp-server-for-revit-python.git (fetch)
```

### 1.2 Установка pyRevit Extension в Revit (20 мин)

**Шаг 1:** Скопировать расширение из форка:
```powershell
# pyRevit Extensions папка (для Revit 2023):
$extPath = "$env:APPDATA\pyRevit\Extensions"
if (-not (Test-Path $extPath)) { New-Item -ItemType Directory -Path $extPath -Force }

# Скопировать расширение
Copy-Item -Path ".\RevitMCPServer.extension" -Destination $extPath -Recurse -Force

# Перезагрузить pyRevit в Revit: вкладка pyRevit → Reload (или перезапустить Revit)
```

**Шаг 2:** Проверить что Routes API расширился:
```powershell
# После перезагрузки pyRevit в Revit:
curl http://localhost:48884/api/v1/revit/status
# Ожидаем: {"status": "connected", "version": "2023", ...}
```

**Что может пойти не так:**
| Проблема | Решение |
|----------|---------|
| Extension не загружается | Проверить структуру: `RevitMCPServer.extension/` должна содержать `extension.json` |
| Routes не появились | pyRevit → Reload. Если не помогает → перезапустить Revit |
| Ошибки IronPython | Проверить лог: `%APPDATA%\pyRevit\pyRevit_20XX.log` |

### 1.3 Запуск MCP сервера (20 мин)

```powershell
cd C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\mcp-server-for-revit-python

# Установить зависимости
uv pip install -r requirements.txt
# Или: uv pip install mcp fastmcp httpx

# Тест: запуск в stdio mode
uv run --with "mcp[cli]" python main.py
# Ожидаем: сервер стартовал, ждёт MCP команд через stdin

# Подключение к mcporter
npx mcporter add revit-mcp --command "uv" --args "run,--with,mcp[cli],python,main.py" --transport stdio --cwd "C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\mcp-server-for-revit-python"

# Проверить
npx mcporter list
# Ожидаем: revit-mcp (12+ tools)
```

**Альтернатива: ручная конфигурация mcporter:**
Добавить в конфиг mcporter (файл зависит от версии):
```json
{
  "revit-mcp": {
    "command": "uv",
    "args": ["run", "--with", "mcp[cli]", "python", "main.py"],
    "transport": "stdio",
    "cwd": "C:\\Users\\kuklev.d.s\\clawd\\projects\\revit-openclaw\\mcp-server-for-revit-python",
    "env": { "REVIT_API_URL": "http://localhost:48884" }
  }
}
```

### 1.4 Первые тесты (30 мин)

Через mcporter CLI или через OpenClaw (Telegram):

| # | Тест | Команда | Ожидаемый результат |
|---|------|---------|---------------------|
| 1 | Статус Revit | `revit-mcp.get_revit_status` | `{"connected": true, "version": "2023"}` |
| 2 | Информация о модели | `revit-mcp.get_revit_model_info` | Имя файла, путь, единицы измерения |
| 3 | Список уровней | `revit-mcp.list_levels` | Массив уровней с отметками |
| 4 | Список видов | `revit-mcp.list_revit_views` | Массив всех видов модели |
| 5 | Текущий вид | `revit-mcp.get_current_view_info` | Информация об активном виде |

### 1.5 Тест code_exec (30 мин)

```python
# Через revit-mcp.execute_revit_code:
# Простой скрипт — подсчёт стен:
code = """
from Autodesk.Revit.DB import FilteredElementCollector, BuiltInCategory
doc = __revit__.ActiveUIDocument.Document
walls = FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_Walls).WhereElementIsNotElementType().ToElements()
result = "Total walls: {}".format(len(walls))
"""
# Ожидаем: "Total walls: XXX"
```

**Что проверить:**
- IronPython работает в контексте Revit
- `__revit__` доступен (это pyRevit variable)
- FilteredElementCollector возвращает элементы
- Результат возвращается через MCP как строка

### 1.6 Тест экспорта видов (20 мин)

```
# Через revit-mcp.get_revit_view:
# Параметры: view_name="Level 1" (или имя вида на русском)
# Ожидаем: PNG изображение (base64 или путь к файлу)
```

**Это УНИКАЛЬНАЯ функция** mcp-server-for-revit-python — единственный MCP с экспортом видов.

### 1.7 Adaptive Review (Фаза 1)

**Записать в PROGRESS.md:**
- [ ] Какие tools работают? Список с результатами тестов
- [ ] Какие tools НЕ работают? Ошибки, причины
- [ ] execute_revit_code: работает ли IronPython?
- [ ] get_revit_view: экспорт видов работает?
- [ ] Latency: сколько мс на каждый вызов?
- [ ] Нужно ли менять план Фазы 2+?

**Go/No-Go Gate (Фаза 1):**

| # | Критерий | Обязательно? |
|---|----------|-------------|
| 1 | revit-mcp виден в `npx mcporter list` | ✅ ДА |
| 2 | `get_revit_status` возвращает connected=true | ✅ ДА |
| 3 | `list_levels` возвращает данные модели | ✅ ДА |
| 4 | `execute_revit_code` исполняет IronPython | ⚠️ Желательно |
| 5 | `get_revit_view` возвращает изображение | ⚠️ Желательно |
| 6 | Через Telegram можно запросить данные из Revit | ✅ ДА |



---

## ФАЗА 2: Наш revit-docs-mcp (4-6 часов)

**Агент:** Opus (архитектура, 2.1-2.2) + Sonnet (реализация, 2.3-2.8)  
**Время:** 4-6 часов | **Зависимости:** Фаза 1 пройдена (но можно параллелить)

### 2.1 Архитектура (Opus, 30 мин)

**Путь:** `projects/revit-openclaw/revit-docs-mcp/`

```
revit-docs-mcp/
├── main.py              # FastMCP сервер (точка входа)
├── tools/
│   ├── __init__.py
│   ├── search_docs.py      # Поиск по revitapidocs.com
│   ├── retrieve_doc.py     # Получение страницы документации
│   ├── retrieve_docs.py    # Пакетное получение (batch)
│   ├── search_library.py   # Building Coder Blog (vector search)
│   ├── search_encyclopedias.py  # Наши энциклопедии
│   └── search_sdk.py       # SDK samples + CHM
├── cache/
│   └── docs.db             # SQLite кэш (документация, embeddings)
├── data/
│   ├── encyclopedias/      # Symlinks к нашим энциклопедиям
│   └── sdk_samples/        # Парсенные SDK samples
├── requirements.txt
└── README.md
```

**Стек:** Python 3.10+ | FastMCP | httpx | BeautifulSoup4 | sqlite3 | openai (embeddings)

**Принцип:** Каждый tool = отдельный файл, регистрируется в main.py через `@mcp.tool()`.

### 2.2 Tool: search-docs (Sonnet, 45 мин)

**Что делает:** Поиск по revitapidocs.com (аналог Rvt_Docs_MCP, но на Python).

```python
@mcp.tool()
async def search_docs(query: str, version: str = "2023") -> list[dict]:
    """Search Revit API documentation on revitapidocs.com.
    Returns list of {name, namespace, summary, slug}."""
    # 1. GET https://www.revitapidocs.com/search?q={query}&v={version}
    # 2. Парсить результаты (HTML или API если есть)
    # 3. Кэшировать в SQLite (query → results, TTL = 7 дней)
    # 4. Вернуть top-10 результатов
```

**Тест:** `search_docs("FilteredElementCollector")` → должен вернуть класс с namespace и описанием.

**Кэширование:** SQLite таблица `doc_search_cache`:
- `query TEXT, version TEXT, results JSON, created_at TIMESTAMP`
- TTL: 7 дней (документация редко меняется)

### 2.3 Tool: retrieve-doc (Sonnet, 30 мин)

```python
@mcp.tool()
async def retrieve_doc(slug: str) -> dict:
    """Retrieve full documentation page by slug.
    Returns {name, namespace, members, remarks, examples}."""
    # 1. GET https://www.revitapidocs.com/{slug}
    # 2. Парсить HTML → структурированный текст (BeautifulSoup)
    # 3. Кэшировать в SQLite (slug → content, TTL = 30 дней)
```

**Тест:** `retrieve_doc("FilteredElementCollector")` → полное описание класса с методами.

### 2.4 Tool: retrieve-docs (batch) (Sonnet, 20 мин)

```python
@mcp.tool()
async def retrieve_docs(slugs: list[str]) -> list[dict]:
    """Batch retrieve multiple documentation pages.
    Parallel requests with rate limiting (max 3 concurrent)."""
    # asyncio.gather с семафором (max_concurrent=3)
    # Rate limit: 1 запрос в секунду
```

### 2.5 Tool: search-library (Building Coder Blog) (Opus + Sonnet, 90 мин)

**Что делает:** Семантический поиск по Building Coder Blog (3000+ постов о Revit API).

**Подготовка данных (одноразово):**
```powershell
# Клонировать блог (Jekyll site)
git clone https://github.com/jeremytammik/tbc.git data/tbc_blog
# Или скачать архив с thebuildingcoder.typepad.com

# Конвертировать HTML → Markdown → chunks
python scripts/prepare_blog.py  # парсинг + chunking (500 tokens per chunk)

# Создать embeddings через OpenAI API
python scripts/create_embeddings.py  # ~$0.50 за ~3000 постов
# Результат: cache/docs.db → таблица blog_embeddings
```

**Runtime (каждый запрос):**
```python
@mcp.tool()
async def search_library(query: str, top_k: int = 5) -> list[dict]:
    """Semantic search across Building Coder Blog posts.
    Uses OpenAI embeddings for similarity search."""
    # 1. Embed query через OpenAI text-embedding-3-small
    # 2. Cosine similarity с хранилищем (SQLite + numpy)
    # 3. Вернуть top_k результатов с контекстом
```

**Тест:** `search_library("how to get wall area")` → посты TBC о Wall.get_Parameter(Area).

**Стоимость:** ~$0.50 одноразово (embeddings) + ~$0.001 за запрос.

### 2.6 Tool: search-encyclopedias (НАШЕ УНИКАЛЬНОЕ) (Sonnet, 60 мин)

**Что делает:** Семантический поиск по нашим 5 энциклопедиям (kladka, monolit, и др.)

```python
@mcp.tool()
async def search_encyclopedias(query: str, section: str = "all", top_k: int = 5) -> list[dict]:
    """Search our construction encyclopedias (masonry, concrete, etc.).
    Sections: kladka, monolit, krovlya, otdelka, all."""
    # 1. Embed query
    # 2. Поиск по энциклопедиям (SQLite FTS5 + embeddings)
    # 3. Вернуть релевантные фрагменты
```

**Энциклопедии (symlinks в data/encyclopedias/):**
- `skills/kladka-expert/ENCYCLOPEDIA_FINAL.md` (96KB)
- `skills/monolit-expert/ENCYCLOPEDIA_MONOLIT.md` (66KB)
- (другие по мере создания)

**Подготовка (одноразово):** chunking → embeddings → SQLite. ~$0.30.

### 2.7 Tool: search-sdk-samples (Sonnet, 60 мин)

```python
@mcp.tool()
async def search_sdk_samples(query: str, language: str = "python") -> list[dict]:
    """Search Revit SDK code samples and CHM documentation.
    Returns relevant code snippets with explanations."""
    # 1. CHM → HTML: hh.exe -decompile (одноразово)
    # 2. HTML → Markdown → chunks → embeddings
    # 3. Семантический поиск
```

**Подготовка CHM (одноразово):**
```powershell
# CHM файл из Revit SDK (обычно в C:\Program Files\Autodesk\Revit 2023\SDK\)
# Или скачать с Autodesk Developer Network
hh.exe -decompile data/sdk_html "RevitAPI.chm"
python scripts/prepare_sdk.py  # HTML → Markdown → chunks
python scripts/create_embeddings.py --source sdk  # ~$0.20
```

### 2.8 Подключение к mcporter (Sonnet, 20 мин)

```powershell
cd C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp

# Установить зависимости
uv pip install fastmcp httpx beautifulsoup4 openai numpy

# Тест локально
python main.py  # stdio mode

# Добавить в mcporter
npx mcporter add revit-docs --command "python" --args "main.py" --transport stdio --cwd "C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp"

# Проверить
npx mcporter list
# Ожидаем: revit-mcp (12+), revit-docs (6+), google-workspace (128), github (26)
```

**Тест каждого tool через mcporter:**

| # | Tool | Тест | Ожидание |
|---|------|------|----------|
| 1 | search-docs | `"FilteredElementCollector"` | 5+ результатов с namespace |
| 2 | retrieve-doc | `"FilteredElementCollector"` | Полное описание класса |
| 3 | retrieve-docs | `["Wall", "Floor"]` | 2 описания |
| 4 | search-library | `"get wall volume"` | Посты TBC с кодом |
| 5 | search-encyclopedias | `"толщина кладки"` | Фрагменты из энциклопедий |
| 6 | search-sdk-samples | `"element parameter"` | SDK код |

### 2.9 Adaptive Review (Фаза 2)

**Go/No-Go Gate:**

| # | Критерий | Обязательно? |
|---|----------|-------------|
| 1 | revit-docs виден в mcporter | ✅ ДА |
| 2 | search-docs возвращает результаты | ✅ ДА |
| 3 | retrieve-doc парсит страницу | ✅ ДА |
| 4 | search-library находит посты TBC | ⚠️ Желательно |
| 5 | search-encyclopedias работает | ⚠️ Желательно |
| 6 | Все кэши работают (повторный запрос быстрее) | ✅ ДА |



---

## ФАЗА 3: Интеграция двух MCP серверов (2-3 часа)

**Агент:** Opus (промпт-инженерия) + Sonnet (тесты)  
**Время:** 2-3 часа | **Зависимости:** Фазы 1 + 2 пройдены

### 3.1 Оба MCP в mcporter одновременно (30 мин)

```powershell
npx mcporter list
# Ожидаем ВСЕ серверы:
# revit-mcp       (12+ tools) — данные из Revit
# revit-docs      (6+ tools)  — документация Revit API
# google-workspace (128 tools) — Sheets, Docs, Drive
# github          (26 tools)  — репозитории
```

**Тест кросс-серверного вызова:**
1. `revit-docs.search_docs("FilteredElementCollector")` → получить API информацию
2. `revit-mcp.execute_revit_code(code)` → использовать этот API в Revit
3. Результат: AI знает правильный API (из docs) и может исполнить его (в Revit)

### 3.2 Связка: docs помогает code_exec (Opus, 60 мин)

**Промпт-стратегия для AI (записать в `templates/revit-code-gen.md`):**

```markdown
Когда пользователь просит данные из Revit:
1. СНАЧАЛА вызови revit-docs.search_docs() — найди правильные классы/методы
2. Если нужен код: вызови revit-docs.retrieve_doc() — получи сигнатуры и примеры
3. Если есть наша энциклопедия: вызови revit-docs.search_encyclopedias()
4. Сгенерируй IronPython код на основе документации
5. Отправь код через revit-mcp.execute_revit_code()
6. Если ошибка: прочитай ошибку → скорректируй код → повтори (макс 3 попытки)
```

**5 тестовых задач:**

| # | Задача | docs tool | revit tool | Ожидание |
|---|--------|-----------|------------|----------|
| 1 | Посчитай все стены | search_docs("Wall") | execute_revit_code | "Walls: XXX" |
| 2 | Найди стены толще 300мм | search_docs("Wall Width") | execute_revit_code | Список стен с ID |
| 3 | Объём всех перекрытий | search_docs("Floor Volume") | execute_revit_code | "Volume: XXX m3" |
| 4 | Список всех помещений | search_docs("Room") | execute_revit_code | Помещения + площади |
| 5 | Площадь кладочных стен | search_encyclopedias("кладка") + search_docs | execute_revit_code | "Area: XXX m2" |

### 3.3 Тест полного цикла (Sonnet, 60 мин)

**Сценарий:** "Сколько кладочных стен в проекте и какой их объём?"

```
1. AI → revit-docs.search_encyclopedias("кладочная стена параметры") → узнаёт что искать
2. AI → revit-docs.search_docs("FilteredElementCollector Wall") → узнаёт API
3. AI → генерирует IronPython код:
   - FilteredElementCollector(doc).OfCategory(OST_Walls)
   - Фильтрация по типу (кирпич/блоки)
   - Суммирование Volume
4. AI → revit-mcp.execute_revit_code(код) → результат
5. AI → пользователю: "В проекте 47 кладочных стен. Общий объём: 234.5 м3"
```

### 3.4 Adaptive Review (Фаза 3)

**Go/No-Go Gate:**

| # | Критерий | Обязательно? |
|---|----------|-------------|
| 1 | Оба MCP работают одновременно | ✅ ДА |
| 2 | docs + code_exec цепочка работает для 3/5 тестов | ✅ ДА |
| 3 | Полный цикл "вопрос → docs → код → Revit → ответ" | ✅ ДА |
| 4 | Latency полного цикла < 15 сек | ⚠️ Желательно |

---

## ФАЗА 4: Тендерные tools (4-8 часов)

**Агент:** Opus (архитектура 4.1-4.2) + Sonnet (реализация 4.3-4.7)  
**Время:** 4-8 часов | **Зависимости:** Фаза 1 (revit-mcp работает)

> **Примечание:** Фаза 4 может идти ПАРАЛЛЕЛЬНО с Фазой 2 и 3 — тендерные tools
> используют только revit-mcp, не revit-docs.

### 4.1 Tool: bim_query (Opus, 60 мин)

**Путь:** `mcp-server-for-revit-python/custom_tools/bim_query.py`

```python
@mcp.tool()
async def bim_query(question: str) -> dict:
    """Query BIM model with natural language.
    Examples: 'сколько стен?', 'площадь помещений 2 этажа', 'объём кладки'.
    Returns structured answer with source data."""
    # 1. AI интерпретирует вопрос → определяет category + filters
    # 2. Вызывает нужные revit-mcp tools (list_levels, get_current_view_elements, etc.)
    # 3. Или генерирует IronPython через execute_revit_code
    # 4. Форматирует ответ для пользователя
```

**Тест:** `bim_query("сколько стен на 2 этаже?")` → `{"answer": "На 2 этаже 34 стены", "data": {...}}`

### 4.2 Tool: bim_volumes (Opus + Sonnet, 90 мин)

```python
@mcp.tool()
async def bim_volumes(
    categories: list[str] = ["Walls", "Floors", "Roofs"],
    group_by: str = "level",  # level | material | type
    level: str = None  # опционально: конкретный уровень
) -> dict:
    """Extract volumes from BIM model grouped by category.
    Returns {category: [{type, level, material, volume_m3, area_m2, count}]}."""
    # IronPython через execute_revit_code:
    # 1. FilteredElementCollector для каждой категории
    # 2. Получить Volume, Area из параметров
    # 3. Группировка по group_by
    # 4. Вернуть JSON
```

**Тест:** `bim_volumes(categories=["Walls"], group_by="material")`
→ `{"Walls": [{"material": "Кирпич", "volume_m3": 234.5, "count": 47}, ...]}`

### 4.3 Tool: bim_to_vor (Sonnet, 120 мин)

```python
@mcp.tool()
async def bim_to_vor(
    mapping_file: str = "default",  # путь к JSON маппингу или "default"
    output_format: str = "json"     # json | excel
) -> dict:
    """Map BIM volumes to VOR (ведомость объёмов работ) positions.
    Uses configurable mapping: Revit categories → VOR line items."""
    # 1. Загрузить маппинг из JSON (custom_tools/mappings/vor_mapping.json)
    # 2. Для каждой позиции маппинга: вызвать bim_volumes()
    # 3. Применить коэффициенты и конвертации единиц
    # 4. Вернуть структуру ВОР с объёмами
```

**Маппинг (настраиваемый JSON):**
```json
{
  "positions": [
    {
      "vor_id": "1.1",
      "name": "Кирпичная кладка наружных стен",
      "unit": "м3",
      "revit_category": "Walls",
      "revit_filter": {"type_contains": "кирпич", "function": "Exterior"},
      "parameter": "Volume"
    },
    {
      "vor_id": "1.2",
      "name": "Кладка перегородок",
      "unit": "м2",
      "revit_category": "Walls",
      "revit_filter": {"type_contains": "кирпич", "function": "Interior"},
      "parameter": "Area"
    }
  ]
}
```

**Тест:** `bim_to_vor()` → ВОР с заполненными объёмами из модели.

### 4.4 Tool: vor_vs_bim (Sonnet, 120 мин)

```python
@mcp.tool()
async def vor_vs_bim(
    vor_file: str,              # путь к Excel ВОР заказчика
    tolerance_percent: float = 3.0  # порог расхождения для красного флага
) -> dict:
    """Compare client's VOR volumes against BIM model.
    Returns analysis with discrepancies and explanations."""
    # 1. Парсить Excel ВОР заказчика (openpyxl)
    # 2. Извлечь объёмы из BIM через bim_volumes()
    # 3. Сопоставить позиции (AI семантический матчинг)
    # 4. Вычислить расхождения (%, абсолютные)
    # 5. Для расхождений > tolerance: сгенерировать объяснение
    # 6. Найти позиции в BIM отсутствующие в ВОР
```

**Вывод:**
```json
{
  "summary": "Проанализировано 42 позиции. Расхождения >3%: 7 позиций",
  "matches": [{"vor": "Кладка стен", "bim_volume": 234.5, "vor_volume": 228.0, "diff_pct": 2.8, "status": "OK"}],
  "red_flags": [{"vor": "Перекрытия", "bim_volume": 456.0, "vor_volume": 380.0, "diff_pct": 20.0, "explanation": "В ВОР не учтены балконные плиты"}],
  "missing_in_vor": ["Лестничные марши (12 шт, 34 м3)", "Пандусы (2 шт, 8 м3)"]
}
```

### 4.5 Tool: bim_audit (Sonnet, 60 мин)

```python
@mcp.tool()
async def bim_audit(checks: list[str] = ["all"]) -> dict:
    """Audit BIM model for common issues.
    Checks: zero_volume, unbound_walls, missing_params, duplicates, unused_families."""
    # Каждая проверка = IronPython скрипт через execute_revit_code
```

### 4.6 Tool: bim_report (Sonnet, 60 мин)

```python
@mcp.tool()
async def bim_report(sections: list[str] = ["summary", "volumes", "audit"]) -> str:
    """Generate comprehensive BIM report for tender.
    Combines model info, volumes, audit results into Markdown report."""
```

### 4.7 Тесты на реальных данных (60 мин)

**Требуется:** Реальный проект Revit (например, Муза или тестовый проект).

| # | Тест | Что проверяем | Критерий успеха |
|---|------|---------------|-----------------|
| 1 | bim_volumes на реальной модели | Объёмы совпадают с ручным подсчётом | ±5% |
| 2 | bim_to_vor с маппингом | Позиции ВОР заполнены корректно | Все позиции |
| 3 | vor_vs_bim с ВОР Музы | Расхождения найдены и объяснены | Red flags верны |
| 4 | bim_audit | Находит известные проблемы модели | ≥80% проблем |
| 5 | bim_report | Отчёт читаемый и полный | Визуальная проверка |

### 4.8 Adaptive Review (Фаза 4)

**Go/No-Go Gate:**

| # | Критерий | Обязательно? |
|---|----------|-------------|
| 1 | bim_volumes извлекает объёмы из реальной модели | ✅ ДА |
| 2 | bim_to_vor генерирует ВОР структуру | ✅ ДА |
| 3 | vor_vs_bim находит расхождения | ✅ ДА |
| 4 | bim_audit находит ≥3 типа проблем | ⚠️ Желательно |
| 5 | Объёмы из BIM совпадают с ручным подсчётом ±5% | ✅ ДА |



---

## ФАЗА 5: Upstream Sync + DevOps (1-2 часа)

**Агент:** Sonnet | **Время:** 1-2 часа | **Зависимости:** Фаза 1 (форк создан)

### 5.1 Настройка upstream sync (30 мин)

```powershell
cd C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\mcp-server-for-revit-python

# Upstream уже добавлен в 1.1, проверить:
git remote -v

# Скрипт синхронизации (upstream-sync.ps1):
```

**Файл `upstream-sync.ps1`:**
```powershell
# Sync upstream changes without breaking our custom tools
git fetch upstream
git checkout main
git merge upstream/main --no-edit
# Если конфликт в custom_tools/ — это НАШЕ, всегда наша версия:
# git checkout --ours custom_tools/
git push origin main
Write-Host "Upstream synced successfully"
```

**Почему нет конфликтов:** Наши tools в `custom_tools/` и `custom_routes/` — этих папок нет в upstream. Конфликты возможны только в `main.py` (если upstream изменит регистрацию tools).

### 5.2 Автоматическая проверка обновлений (30 мин)

**Через OpenClaw cron (раз в день):**
```powershell
# Скрипт check-upstream.ps1:
cd C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\mcp-server-for-revit-python
git fetch upstream
$behind = git rev-list --count HEAD..upstream/main
if ($behind -gt 0) {
    Write-Host "UPSTREAM_UPDATED: $behind new commits"
    # Coordinator получит уведомление через cron output
} else {
    Write-Host "UP_TO_DATE"
}
```

### 5.3 Документация (30 мин)

**README.md для нашего форка:**
- Что изменено vs upstream
- Установка с нуля (для нового компа)
- Как добавить новый custom tool
- Как обновить с upstream

---

## ФАЗА 6: Финальное тестирование + Polish (2-4 часа)

**Агент:** Sonnet (тесты) + Opus (quality review)  
**Время:** 2-4 часа | **Зависимости:** Фазы 1-4 пройдены

### 6.1 End-to-end тесты (60 мин)

10 сценариев от простого к сложному:

| # | Сценарий | Tools задействованы | Критерий |
|---|----------|---------------------|----------|
| 1 | "Revit работает?" | get_revit_status | connected=true |
| 2 | "Какие уровни в модели?" | list_levels | Список с отметками |
| 3 | "Сколько стен?" | execute_revit_code | Число > 0 |
| 4 | "Покажи план 1 этажа" | get_revit_view | PNG изображение |
| 5 | "Найди все стены толще 300мм" | execute_revit_code + docs | Список стен |
| 6 | "Объёмы кладки по этажам" | bim_volumes | Таблица объёмов |
| 7 | "Сделай ВОР из модели" | bim_to_vor | JSON/Excel с объёмами |
| 8 | "Сравни ВОР заказчика с моделью" | vor_vs_bim | Отчёт с расхождениями |
| 9 | "Проверь модель на ошибки" | bim_audit | Список проблем |
| 10 | "Полный отчёт для тендера" | bim_report | Markdown отчёт |

### 6.2 Производительность (30 мин)

| Tool | Допустимое время | Если дольше |
|------|-----------------|-------------|
| get_revit_status | < 1 сек | Проверить сеть / порт |
| list_levels | < 2 сек | OK |
| execute_revit_code (простой) | < 3 сек | OK |
| execute_revit_code (batch 1000+) | < 10 сек | Разбить на порции |
| bim_volumes | < 10 сек | Кэширование |
| bim_to_vor | < 15 сек | OK |
| vor_vs_bim | < 30 сек | Оптимизация парсинга |
| search_docs | < 3 сек (с кэшем < 100ms) | Проверить кэш |

### 6.3 Error handling (30 мин)

| Ситуация | Ожидаемое поведение |
|----------|---------------------|
| Revit закрыт | `{"error": "Revit не запущен. Запустите Revit и откройте проект."}` |
| pyRevit Routes не отвечает | `{"error": "pyRevit Routes не отвечает на порту 48884. Проверьте Settings → Routes."}` |
| Нет открытого проекта | `{"error": "В Revit нет открытого проекта."}` |
| Сеть упала (для docs MCP) | Fallback на кэш. Если кэша нет: `{"error": "Нет доступа к документации."}` |
| IronPython ошибка в code_exec | Вернуть traceback + AI попытка исправить (макс 3 раза) |
| Таймаут (>30 сек) | `{"error": "Revit не ответил за 30 секунд. Модель слишком большая?"}` |

### 6.4 Документация для Господина (30 мин)

**Файл:** `projects/revit-openclaw/USER_GUIDE.md`

Содержание:
- Как запустить (чеклист: Revit → pyRevit → проект → mcporter)
- Примеры команд через Telegram (10 примеров)
- Что умеет (список tools)
- Что НЕ умеет (запись в модель — ограничена, multi-doc — нет)
- Как обновить (upstream sync)
- Troubleshooting (5 частых проблем)

### 6.5 Quality Gate (Opus, 30 мин)

Opus проверяет ВСЁ:
1. Код чистый, документированный?
2. Тесты покрывают основные сценарии?
3. Error handling graceful?
4. Документация полная?
5. "Would a senior engineer approve this?"

### 6.6 Финальный отчёт

**Файл:** `projects/revit-openclaw/FINAL_REPORT.md`
- Что реализовано (список tools с описанием)
- Что работает / что нет
- Метрики (latency, accuracy)
- Следующие шаги (расширение)



---

## Риски и митигации

| # | Риск | Вероятность | Влияние | Фаза | Митигация |
|---|------|-------------|---------|------|-----------|
| R1 | pyRevit не ставится или Routes нет в версии | Средняя | Блокер | 0 | Попробовать nightly build; fallback: TS путь (revit-mcp + revit-mcp-plugin) |
| R2 | pyRevit Routes API нестабилен (draft) | Средняя | Высокое | 0-1 | Обернуть в retry с backoff; мониторить pyRevit changelog |
| R3 | execute_revit_code не работает | Низкая | Среднее | 1 | Основные данные получаем через built-in tools; code_exec = бонус |
| R4 | revitapidocs.com меняет структуру HTML | Низкая | Среднее | 2 | Кэш на 30 дней; адаптировать парсер при изменении |
| R5 | OpenAI embeddings дорожают | Низкая | Низкое | 2 | text-embedding-3-small стоит копейки; fallback: SQLite FTS5 без embeddings |
| R6 | Объёмы из Revit не совпадают с ручным подсчётом | Средняя | Высокое | 4 | Калибровка на реальном проекте; документировать погрешность |
| R7 | Upstream ломает наш fork | Низкая | Среднее | 5 | Наши tools в отдельной папке; merge конфликты маловероятны |
| R8 | Revit зависает при тяжёлых MCP запросах | Средняя | Среднее | 1-4 | Batch по 100 элементов; timeout 30 сек; предупреждение пользователю |
| R9 | pyRevit конфликт с Dynamo | Низкая | Среднее | 0 | Не использовать Dynamo Python nodes одновременно с pyRevit |
| R10 | Обновление Revit 2023→2026 ломает всё | Низкая | Высокое | Все | Тестировать перед обновлением; pyRevit поддерживает несколько версий |

---

## Зависимости между фазами

```
ФАЗА 0: Подготовка окружения
  │
  ├─→ ФАЗА 1: revit-mcp-python ──→ ФАЗА 3: Интеграция ──→ ФАЗА 6: Тестирование
  │       │                              ↑
  │       ├─→ ФАЗА 4: Тендерные tools ──┘
  │       │
  │       └─→ ФАЗА 5: Upstream Sync (независимая)
  │
  └─→ ФАЗА 2: revit-docs-mcp (ПАРАЛЛЕЛЬНО с Фазой 1 после её шага 1.3)
                    │
                    └──→ ФАЗА 3: Интеграция (нужны обе Фазы 1 + 2)
```

**Критический путь:** Фаза 0 → Фаза 1 → Фаза 3 → Фаза 6
**Параллельные ветки:** Фаза 2 (после 1.3), Фаза 4 (после 1.4), Фаза 5 (после 1.1)

---

## Параллелизация

### Что можно делать одновременно

| Поток A (Sonnet) | Поток B (Opus/Sonnet) | Когда |
|---|----|-----|
| Фаза 1: форк + настройка revit-mcp | Фаза 2.1: архитектура docs-mcp (Opus) | После Фазы 0 |
| Фаза 1.4-1.7: тесты revit-mcp | Фаза 2.2-2.4: реализация docs tools (Sonnet) | После 1.3 |
| Фаза 4: тендерные tools | Фаза 2.5-2.7: embeddings, кэши | После 1.4 |
| Фаза 5: upstream sync | Фаза 6.1-6.3: тесты | Любое время |

### Распределение агентов

| Фаза | Шаг | Агент | Почему |
|------|-----|-------|--------|
| 0 | Все | Sonnet | Рутина: скачать, установить, проверить |
| 1 | 1.1-1.3 | Sonnet | Форк, настройка, git |
| 1 | 1.4-1.7 | Sonnet | Тестирование |
| 2 | 2.1 | **Opus** | Архитектура docs-mcp — нетривиальное решение |
| 2 | 2.2-2.4 | Sonnet | Реализация по спецификации Opus |
| 2 | 2.5 | **Opus** | Embeddings стратегия, chunking — важные решения |
| 2 | 2.6-2.8 | Sonnet | Реализация + тесты |
| 3 | 3.1-3.2 | **Opus** | Промпт-инженерия для code_exec + docs |
| 3 | 3.3-3.4 | Sonnet | Тестирование |
| 4 | 4.1-4.2 | **Opus** | Архитектура bim_query, bim_volumes |
| 4 | 4.3-4.7 | Sonnet | Реализация + тесты |
| 5 | Все | Sonnet | DevOps рутина |
| 6 | 6.1-6.3 | Sonnet | Тесты |
| 6 | 6.5 | **Opus** | Quality review |

---

## Критерии успеха проекта

| Уровень | Описание | Фазы | Время |
|---------|----------|------|-------|
| **MVP** | AI запрашивает данные из Revit через Telegram (статус, уровни, виды, элементы) | 0 + 1 | ~4 часа |
| **Целевой** | Полный тендерный цикл: BIM → объёмы → ВОР → Sheets + верификация ВОР заказчика | 0-4 | ~16 часов |
| **Максимальный** | + docs MCP с RAG + аудит + code_exec с документацией + upstream sync | 0-6 | ~24 часа |

---

## Оценка времени

### По фазам (последовательно)

| Фаза | Мин | Макс | Агент |
|------|-----|------|-------|
| 0: Подготовка | 30 мин | 60 мин | Sonnet + Господин (ручная работа) |
| 1: revit-mcp-python | 2 ч | 4 ч | Sonnet |
| 2: revit-docs-mcp | 4 ч | 6 ч | Opus + Sonnet |
| 3: Интеграция | 2 ч | 3 ч | Opus + Sonnet |
| 4: Тендерные tools | 4 ч | 8 ч | Opus + Sonnet |
| 5: Upstream Sync | 1 ч | 2 ч | Sonnet |
| 6: Тестирование | 2 ч | 4 ч | Sonnet + Opus |
| **Итого (последовательно)** | **15.5 ч** | **27 ч** | |

### С параллелизацией

| Поток | Фазы | Время |
|-------|------|-------|
| Критический путь | 0 → 1 → 3 → 6 | 6.5-11 ч |
| Параллельный A | 2 (после 1.3) | 4-6 ч (параллельно) |
| Параллельный B | 4 (после 1.4) | 4-8 ч (параллельно) |
| Параллельный C | 5 (после 1.1) | 1-2 ч (параллельно) |
| **Итого (с параллелизацией)** | | **~12-18 ч** |

### Реалистичная оценка

С учётом debug-времени, перезапусков Revit и человеческого фактора:
- **MVP (Фазы 0-1):** 1 рабочий день (4-5 часов чистого времени)
- **Целевой (Фазы 0-4):** 2-3 рабочих дня
- **Максимальный (Фазы 0-6):** 3-4 рабочих дня

> **ВАЖНО:** Фаза 0 требует участия Господина (установка pyRevit, проверка в Revit).
> Остальные фазы могут выполняться агентами автономно.

---

*Конец MASTER PLAN v1.0. Обновлять при Adaptive Review после каждой фазы.*

