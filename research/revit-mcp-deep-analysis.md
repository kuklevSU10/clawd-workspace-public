# Глубокий анализ Revit MCP серверов

> Дата анализа: 22 февраля 2026  
> Аналитик: Субагент revit-mcp-deep-analysis  
> Цель: выбор лучшего Revit MCP сервера для OpenClaw + тендерные задачи + code_exec

---

## 1. Экосистема mcp-servers-for-revit (GitHub Organization)

**Организация:** [mcp-servers-for-revit](https://github.com/mcp-servers-for-revit)  
**Суммарно:** ~687 звёзд (354+195+90+48)  
**Ключевые контрибьюторы:** lisiting01 (основатель), jmcouffin (активный контрибьютор в нескольких репо), JotaDeRodriguez (автор Python-сервера)

### Как связаны проекты экосистемы

Это **ОДНА экосистема из 4 взаимосвязанных компонентов**:

```
MCP Client (Claude/Cline/etc.)
    ↕ stdio (MCP protocol)
revit-mcp (TypeScript MCP server) ←OR→ mcp-server-for-revit-python (Python MCP server)
    ↕ TCP Socket                         ↕ HTTP (pyRevit Routes API)
revit-mcp-plugin (C# Revit Add-in)      pyRevit Extension (IronPython внутри Revit)
    ↓ loads
revit-mcp-commandset (C# DLL команд)
```

**Два варианта подключения:**
1. **TypeScript путь:** revit-mcp (TS) → Socket → revit-mcp-plugin (C#) → revit-mcp-commandset (C# DLL)
2. **Python путь:** mcp-server-for-revit-python → HTTP → pyRevit Routes API (IronPython в Revit)

Они НЕ конкурируют, а предлагают два альтернативных стека.


### 1a. revit-mcp (TypeScript MCP Server, 354 stars)

**URL:** https://github.com/mcp-servers-for-revit/revit-mcp  
**Язык:** TypeScript | **Лицензия:** MIT | **Последний push:** 2026-02-11  
**Контрибьюторы:** 5+ (lisiting01 - 20 коммитов, jmcouffin - 3)  
**Open Issues:** 7 | **Releases:** нет (только npm build)

#### A. Техническая архитектура
- **Компоненты:** MCP-сервер (Node.js/TypeScript), подключается к Revit через Socket
- **Транспорт MCP:** stdio (стандартный для Claude Desktop)
- **Транспорт к Revit:** TCP Socket (к revit-mcp-plugin)
- **Порт:** не указан явно (настраивается в plugin)
- **Связь с Revit:** через revit-mcp-plugin → ExternalEvent + SocketService
- **Однопоточность:** решена через ExternalEventManager в C# плагине

#### B. Реальный функционал (15 tools)
- get_current_view_info, get_current_view_elements, get_available_family_types
- get_selected_elements, create_point_based_element (двери, окна, мебель)
- create_line_based_element (стены, балки, трубы)
- create_surface_based_element (полы, потолки)
- delete_elements, reset_model, modify_element
- search_modules, use_module
- **send_code_to_revit** (C# код в Revit) 
- color_splash, tag_walls

**code_exec:** ДА - send_code_to_revit (C# код)  
**Чтение элементов:** Да  
**Создание элементов:** Да (point/line/surface-based)  
**Экспорт видов как изображения:** Нет  
**MEP:** Частично (pipes в create_line_based_element)

**ПРОБЛЕМА в Issues:** #30 и #32 - send_code_to_revit возвращает "Method not found". Известный баг.

#### C. Зрелость проекта
- Создан: 2025-03-17, последний push: 2026-02-11 - **АКТИВЕН**
- 5 контрибьюторов, Issues обрабатываются
- Releases: нет формальных версий
- Документация: хороший README с архитектурной диаграммой (EN + CN)

#### D. Установка и зависимости
- Node.js 18+, npm install + npm run build
- ТАКЖЕ нужен revit-mcp-plugin (C#) + revit-mcp-commandset (C# DLL)
- 3-4 шага установки (сервер + плагин + commandset)

#### E. Совместимость
- Revit 2019-2024 (через plugin), 2025/2026 пока нет
- **stdio транспорт -> совместим с mcporter/OpenClaw**

#### F. Расширяемость
- Модульная (command pattern): CommandProject DLL загружаются динамически
- Для нового tool: C# command + TS tool definition = пересборка обоих


### 1b. revit-mcp-plugin (C# Revit Plugin, 195 stars)

**URL:** https://github.com/mcp-servers-for-revit/revit-mcp-plugin  
**Язык:** C# | **Лицензия:** MIT | **Последний push:** 2026-02-09  
**Контрибьюторы:** 5+ (huyan1458 - 9, lisiting01 - 5, jmcouffin - 4)  
**Open Issues:** 5 | **Releases:** v1.0.0 (2025-04-05), v1.0.1 (2025-04-07)

Это **плагин-мост между MCP сервером и Revit**. Не работает самостоятельно.

#### Ключевые компоненты
- **SocketService.cs** - TCP-сокет сервер внутри Revit
- **ExternalEventManager.cs** - управление ExternalEvent для безопасного обращения к Revit API
- **CommandManager.cs** - менеджер команд (загружает DLL commandset'ов)
- **CommandExecutor.cs** - исполнитель команд в контексте Revit
- **WPF UI** - Settings панель для управления загруженными командами

#### Архитектура однопоточности
ExternalEvent - стандартный паттерн Revit API. Плагин получает запрос по Socket -> ставит в очередь ExternalEvent -> Revit вызывает обработчик в UI-потоке -> результат возвращается по Socket.

#### Совместимость: Revit 2019-2024
В Issues #28 и #30 просят поддержку Revit 2026.

#### Модульность команд
Команды загружаются из отдельных DLL (commandset папки). Структура:
```
CommandSetName/
  2019/ 2020/ 2021/ 2022/ 2023/ 2024/  # DLL под каждую версию
  command.json                          # конфигурация
```


### 1c. mcp-server-for-revit-python (Python MCP Server, 90 stars)

**URL:** https://github.com/mcp-servers-for-revit/mcp-server-for-revit-python  
**Язык:** Python | **Лицензия:** MIT | **Последний push:** 2026-02-20  
**Контрибьюторы:** 4 (JotaDeRodriguez - 42, jmcouffin - 16, Copilot - 7)  
**Open Issues:** 0 | **Releases:** нет

#### A. Техническая архитектура
- **MCP Server:** Python (FastMCP), stdio ИЛИ SSE ИЛИ Streamable HTTP
- **Связь с Revit:** HTTP запросы к pyRevit Routes API (port 48884)
- **В Revit:** pyRevit Extension (IronPython модули)
- **Порт:** 48884 (pyRevit Routes по умолчанию)
- **Однопоточность:** pyRevit Routes обрабатывает запросы в Revit-контексте
- **НЕ нужен revit-mcp-plugin!** Использует pyRevit как мост

#### B. Реальный функционал
**Реализовано (12 tools):**
- get_revit_status - проверка связи
- get_revit_model_info - информация о модели
- list_levels - уровни с отметками
- **get_revit_view** - **экспорт вида как изображение!**
- list_revit_views - список всех видов
- place_family - размещение семейств
- list_families, list_family_categories - каталог семейств
- get_current_view_info, get_current_view_elements
- create_point_based_element
- color_splash
- **execute_revit_code** - **IronPython код в Revit!**

**Pending (10 tools):** get_selected, create_line/surface, delete, modify, reset, tag_walls, search/use_module

**code_exec:** ДА - execute_revit_code (IronPython в Revit)  
**Чтение элементов:** Да (view_elements, model_info)  
**Создание элементов:** Частично (point-based, families; line/surface pending)  
**Экспорт видов:** ДА (get_revit_view - единственный с этой функцией!)  
**MEP:** Нет явно

#### C. Зрелость
- **Самый активный проект!** Push 2026-02-20, 42 коммита основного автора
- Хорошая документация с примерами создания своих tools
- Предоставляет LLM.txt для контекста AI

#### D. Установка
- Python + uv (менеджер пакетов)
- pyRevit (с включённым Routes Server)
- `uv run --with "mcp[cli]" main.py`
- Или `mcp install main.py` для Claude Desktop
- **ПРОЩЕ всего:** 2 шага (pyRevit + запуск сервера)

#### E. Совместимость
- pyRevit работает с Revit 2019-2025+ (зависит от версии pyRevit)
- **stdio + SSE + streamable-http** → максимальная гибкость для OpenClaw
- pyRevit может конфликтовать с другими pyRevit расширениями

#### F. Расширяемость
- **ЛУЧШАЯ из всех!** Модульная архитектура:
  1. Создай route в pyRevit Extension (Python файл)  
  2. Создай tool в tools/ (Python файл)
  3. Зарегистрируй в startup.py и tools/__init__.py
- НЕ нужно пересобирать! Просто добавь .py файлы и перезагрузи pyRevit
- Подробная инструкция в README (Part 1-3)


### 1d. revit-mcp-commandset (C# Command DLLs, 48 stars)

**URL:** https://github.com/mcp-servers-for-revit/revit-mcp-commandset  
**Язык:** C# | **Лицензия:** MIT | **Последний push:** 2026-01-03  
**Контрибьюторы:** ~3 | **Open Issues:** 3 | **24 коммита**

Это **набор C# команд** для revit-mcp-plugin. Реализует CRUD операции:
- Создание элементов (стены, полы, двери, окна)  
- Чтение параметров  
- Модификация  
- Удаление  
- send_code_to_revit (C# code execution)

#### Установка
- Компилируется в Visual Studio → DLL
- Копируется в папку CommandSet плагина
- command.json описывает доступные команды

**ВАЖНО:** Имена команд ДОЛЖНЫ совпадать между revit-mcp (TS) и commandset (C#), иначе AI не найдёт их.

### Резюме экосистемы mcp-servers-for-revit

| Компонент | Роль | Язык | Можно ли без него? |
|-----------|------|------|--------------------|
| revit-mcp | MCP Server (stdio) | TypeScript | Можно заменить на Python вариант |
| revit-mcp-plugin | Мост Revit<->MCP | C# | Нужен для TS пути; НЕ нужен для Python пути |
| revit-mcp-commandset | Реализация команд | C# | Нужен для TS пути |
| mcp-server-for-revit-python | Альтернативный MCP Server | Python | Автономен с pyRevit |

**Вывод:** Python-путь ПРОЩЕ (2 компонента vs 3), но TS-путь имеет больше реализованных tools.

---

## 2. ZedMoster/revit-mcp (32 stars)

**URL:** https://github.com/ZedMoster/revit-mcp  
**Язык:** Python | **Лицензия:** MIT | **Последний push:** 2025-12-24  
**Контрибьюторы:** 2 (ZedMoster, QinWeijia111) | **Open Issues:** 0

#### A. Техническая архитектура
- **MCP Server:** Python, транспорт stdio
- **Связь с Revit:** через xml.Revit плагин (собственный закрытый Revit Add-in)
- **Зависимость:** xml.Revit версии 1.3.4.3+
- **Порт:** не указан (внутренний протокол xml.Revit)
- **Однопоточность:** решена внутри xml.Revit плагина

#### B. Реальный функционал (27 tools!)
**Самый широкий набор tools:**
- Базовые: get_commands, execute_commands, call_func, get_view_data, get_selected_elements
- Элементы: find_elements, parameter_elements, get_locations, update_elements, delete_elements, show_elements, move_elements
- Создание: create_levels, create_floors, create_floor_plan_views, create_grids
- Создание: create_walls, create_rooms, create_room_tags, create_room_separation_lines
- Создание: create_doors, create_windows (create_door_windows)
- **MEP: create_ducts, create_pipes, create_cable_trays** 
- Создание: create_family_instances, create_sheets
- Прочее: link_dwg_and_activate_view

**code_exec:** Нет явного code_exec, но есть call_func и execute_commands  
**Чтение элементов:** Да (find, parameters, locations)  
**Создание:** Максимальное (стены, полы, уровни, сетки, комнаты, двери, окна, MEP)  
**Экспорт видов:** get_view_data (не ясно, изображение ли)  
**MEP:** ДА - ducts, pipes, cable_trays (единственный с полноценной MEP!)

#### C. Зрелость
- Последний push: 2025-12-24 - **УСТАРЕЛ** (2 месяца назад)
- Всего 2 контрибьютора, минимум коммитов
- 0 открытых issues (но может быть мало пользователей)
- Нет releases, нет формальных версий
- README хороший, но краткий

#### D. Установка
- Python 3.10+, uv менеджер
- `pip install revit-mcp` - **есть pip install!**
- `uvx revit-mcp` для запуска
- **xml.Revit плагин** 1.3.4.3+ (закрытый коммерческий?)
- Установка в 2-3 шага

#### E. Совместимость
- Revit 2019-2024 (с xml.Revit плагином)
- **stdio транспорт -> совместим с mcporter**
- **РИСК:** xml.Revit - это ЗАКРЫТАЯ зависимость! Не ясно, бесплатен ли он

#### F. Расширяемость
- Можно создать custom MCP DLL (реализовать IMCPMethod интерфейс)
- JSON-RPC 2.0 для коммуникации
- Нужна компиляция DLL - не самая простая расширяемость


---

## 3. oakplank/RevitMCP (26 stars)

**URL:** https://github.com/oakplank/RevitMCP  
**Язык:** Python | **Лицензия:** нет | **Последний push:** 2026-02-19  
**Контрибьюторы:** 1 (oakplank - 26 коммитов) | **Open Issues:** 1

#### A. Техническая архитектура
- **Компоненты:** pyRevit Extension + внешний Python-сервер (server.py)
- **Транспорт к Revit:** HTTP (pyRevit Routes API, port 48884)
- **MCP транспорт:** Два режима:
  - `--surface web` — Flask web UI с чатом (по умолчанию)
  - `--surface mcp` — stdio для Claude Desktop
- **Порт:** pyRevit Routes 48884 → server.py 8000
- **Однопоточность:** через pyRevit Routes
- **AI интеграция:** Встроенный web UI с выбором модели (GPT-5.2, Claude Sonnet 4, Gemini 3 Pro и др.)

#### B. Реальный функционал
- Element Selection и Filtering по категории/свойствам
- Project Information Access
- Element Parameter Management (чтение/запись с валидацией типов)
- **Sheet/View Placement** — автоматическое размещение видов на листах (fuzzy matching по имени)
- **code_exec:** Нет (нет отправки произвольного кода)
- **Чтение элементов:** Да (фильтрация, параметры)
- **Создание элементов:** Ограничено (sheets, viewport placement)
- **Экспорт видов:** Нет
- **MEP:** Нет

#### C. Зрелость
- Последний push: 2026-02-19 — **САМЫЙ СВЕЖИЙ** из всех
- Но 1 контрибьютор — одиночный проект
- 1 open issue (#5 — Added Revit icon & web window style)
- Нет releases, нет лицензии (РИСК!)
- README очень подробный (troubleshooting, модели, конфигурация)
- Обновлён для Feb 2026 моделей (GPT-5.2, Claude Opus 4)

#### D. Установка
- pyRevit (Routes enabled)
- Python (для server.py — Flask/FastAPI)
- Копировать RevitMCP.extension в pyRevit extensions
- В Revit есть кнопка "Launch RevitMCP" для запуска сервера
- ~4 шага установки

#### E. Совместимость
- Revit: любая с pyRevit
- **stdio режим (--surface mcp) -> совместим с mcporter**
- pyRevit Routes может конфликтовать с другими Routes расширениями

#### F. Расширяемость
- Добавление маршрутов в startup.py (pyRevit)
- Flask routes для web UI
- Модульная, но не документирована для сторонних разработчиков

---

## 4. DTDucas/RevitMCPSDK (23 stars)

**URL:** https://github.com/DTDucas/RevitMCPSDK  
**Язык:** C# | **Лицензия:** MIT | **Последний push:** 2025-09-13  
**Контрибьюторы:** 1 (DTDucas - 31 коммит) | **Open Issues:** 0  
**Releases:** v0.0.3, v0.1.0 (2025-09-03)

#### A. Техническая архитектура
- **Это SDK, а не готовый MCP сервер!**
- NuGet пакет для разработки Revit MCP плагинов
- JSON-RPC 2.0 коммуникация
- MVVM архитектура, SOLID принципы
- ExternalEvent framework для thread-safe операций
- **Поддержка Revit 2020-2026** (NuGet пакеты для каждой версии)

#### B. Реальный функционал
- Сам по себе НЕ предоставляет tools — это ФРЕЙМВОРК
- Предоставляет базовые классы: ExternalEventCommandBase, CommandRegistry, CommandResult
- Стандартизированная обработка ошибок (JsonRPCErrorCodes)
- Versioning между версиями Revit

#### C. Зрелость
- Последний push: **2025-09-13 — МЁРТВ (5 месяцев)**
- 1 контрибьютор, 0 issues
- Есть NuGet пакеты (формальные releases)
- Хорошая документация с примерами кода

#### D. Установка
- Visual Studio + .NET
- `Install-Package RevitMCPSDK -Version 2024.0.0.1`
- Для разработчиков, не для конечных пользователей

#### E. Совместимость
- Revit 2020-2026 (максимальный охват!)
- Нет MCP транспорта — нужно самому реализовать
- НЕ совместим с mcporter напрямую

#### F. Расширяемость
- ЭТО И ЕСТЬ фреймворк для расширяемости
- Создание команд через наследование ExternalEventCommandBase
- Чистая архитектура, хорошие примеры


---

## 5. Другие проекты

### 5a. kaitpw/Rvt_Docs_MCP (21 stars)

**URL:** https://github.com/kaitpw/Rvt_Docs_MCP  
**Язык:** TypeScript (Deno) | **Лицензия:** нет | **Последний push:** 2025-08-15  
**Контрибьюторы:** 1 | **Open Issues:** 0

**ЭТО НЕ MCP СЕРВЕР ДЛЯ REVIT!** Это MCP-сервер для **документации Revit API**.

#### Что делает:
- search-docs: поиск по документации Revit API
- retrieve-doc: получение страницы документации по slug
- retrieve-docs: пакетное получение документации
- search-library: семантический поиск по Building Coder blog (OpenAI vector store)

#### Зачем нужен:
- Помогает AI НЕ галлюцинировать классы и методы Revit API
- Использует rvtdocs.com и revitapidocs.com
- Полезен как ДОПОЛНЕНИЕ к любому Revit MCP серверу

#### Установка:
- Скомпилированный бинарник из Releases (Windows/macOS)
- stdio транспорт -> совместим с mcporter
- Опционально: OpenAI API key для search-library

**Вердикт:** Отличный вспомогательный инструмент, но не замена Revit MCP.

---

### 5b. shuotao/REVIT_MCP_study (35 stars)

**URL:** https://github.com/shuotao/REVIT_MCP_study  
**Язык:** HTML/TypeScript/C# | **Лицензия:** нет | **Последний push:** 2026-02-21  
**Контрибьюторы:** 4 (shuotao - 59 коммитов) | **Open Issues:** 0

#### Что это:
- **Учебный проект** ("LEARN HOW TO BUILD UP YOUR REVIT MCP")
- Тайваньский автор, документация на традиционном китайском
- Полная реализация: C# Add-in (WebSocket) + TypeScript MCP Server

#### Архитектура:
- **Revit Add-in:** C# (.NET Framework 4.8), WebSocket server на port 8964
- **MCP Server:** TypeScript (Node.js), подключается к WebSocket
- **Транспорт MCP:** stdio
- **Revit:** 2022/2023/2024

#### Функционал:
- create_wall, query_elements, create_floor и другие базовые операции
- Revit Add-in с UI панелью "MCP Tools" и кнопкой вкл/выкл
- Поддержка 5 AI платформ: Claude Desktop, Gemini CLI, VS Code Copilot, Google Antigravity, встроенный chat
- Встроенный chat в Revit (WPF окно с Gemini API)

#### Плюсы:
- Очень подробная документация (пошаговая для начинающих)
- Видео-демо на YouTube
- Активен (push 2026-02-21)
- Install script (install-addon.ps1)

#### Минусы:
- Учебный проект, не production-ready
- Документация только на китайском
- Нет формализованного API для расширения

---

### 5c. PiggyAndrew/revit_mcp (18 stars)

**URL:** https://github.com/PiggyAndrew/revit_mcp  
**Язык:** TypeScript | **Лицензия:** MIT | **Последний push:** 2026-02-01  
**Контрибьюторы:** 1 (PiggyAndrew - 4 коммита) | **Open Issues:** 1

#### Архитектура:
- TypeScript MCP Server (stdio)
- WebSocket к Revit plugin
- Порт: 8080 (настраивается через env REVIT_PORT)

#### Функционал:
- Model Information (имя, путь, версия)
- Element Management (query, filter, batch operations)
- View & Level Control
- Fallback на mock data при отсутствии подключения к Revit

#### Вердикт:
- Минимальный проект (4 коммита)
- Fallback на mock data = полезно для разработки
- Но слишком сырой для production


---

## 6. Сравнительная таблица

| Критерий | revit-mcp (TS) | python-server | ZedMoster | oakplank | RevitMCPSDK | shuotao | PiggyAndrew |
|----------|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Stars** | 354 | 90 | 32 | 26 | 23 | 35 | 18 |
| **Последний push** | 2026-02 | 2026-02 | 2025-12 | 2026-02 | 2025-09 | 2026-02 | 2026-02 |
| **Контрибьюторы** | 5+ | 4 | 2 | 1 | 1 | 4 | 1 |
| **Язык сервера** | TypeScript | Python | Python | Python | C# SDK | TypeScript | TypeScript |
| **Транспорт MCP** | stdio | stdio/SSE/HTTP | stdio | stdio/web | - | stdio | stdio |
| **Транспорт к Revit** | TCP Socket | HTTP (pyRevit) | xml.Revit | HTTP (pyRevit) | - | WebSocket | WebSocket |
| **Нужен pyRevit?** | Нет | ДА | Нет | ДА | Нет | Нет | Нет |
| **Нужен Node.js?** | ДА | Нет | Нет | Нет | Нет | ДА | ДА |
| **Tools (реализовано)** | 15 | 12 | 27 | ~6 | 0 (SDK) | ~5 | ~4 |
| **code_exec** | C# | IronPython | Нет | Нет | - | Нет | Нет |
| **Экспорт видов** | Нет | ДА | ? | Нет | - | Нет | Нет |
| **MEP поддержка** | Частично | Нет | ДА | Нет | - | Нет | Нет |
| **Создание стен** | ДА | Pending | ДА | Нет | - | ДА | Нет |
| **Чтение параметров** | ДА | ДА | ДА | ДА | - | ДА | ДА |
| **Revit версии** | 2019-2024 | pyRevit зависит | 2019-2024 | pyRevit | 2020-2026 | 2022-2024 | 2023+ |
| **Шагов установки** | 3-4 | 2-3 | 2-3 | 3-4 | npm install | 4-5 | 2-3 |
| **pip/npm install** | npm | uv | pip install | нет | NuGet | npm | npm |
| **Расширяемость** | C# DLL | Python файлы | C# DLL | Python | C# SDK | Нет | Нет |
| **Лицензия** | MIT | MIT | MIT | НЕТ | MIT | НЕТ | MIT |
| **mcporter совместим** | ДА | ДА | ДА | ДА | НЕТ | ДА | ДА |
| **Закрытые зависимости** | Нет | Нет | xml.Revit | Нет | Нет | Нет | Нет |
| **Multi-document** | Нет | Нет | Нет | Нет | - | Нет | Нет |
| **Error handling** | Базовый | Хороший | Базовый | Средний | Отличный | Базовый | Mock fallback |


---

## 7. Анализ рисков каждого проекта

### revit-mcp (TS) + plugin + commandset
- **РИСК СРЕДНИЙ:** Три связанных репозитория = сложность синхронизации
- send_code_to_revit баги (#30, #32) — key feature для нас сломан
- Нет поддержки Revit 2025/2026
- Нужно компилировать C# DLL — нужен Visual Studio
- Организация активна, баги могут быть исправлены

### mcp-server-for-revit-python
- **РИСК НИЗКИЙ:** Самый активный проект, хорошая документация
- Зависит от pyRevit — нужно установить и настроить
- pyRevit Routes API в "draft" состоянии (может измениться)
- Нет аутентификации (security risk для production)
- 10 tools ещё в pending — но можно дописать самим (Python!)

### ZedMoster/revit-mcp
- **РИСК ВЫСОКИЙ:** Зависимость от ЗАКРЫТОГО xml.Revit плагина
- Непонятна лицензия и доступность xml.Revit
- Если xml.Revit платный/недоступен — проект бесполезен
- Проект притих (2 месяца без коммитов)
- Но функционал самый богатый (27 tools, MEP!)

### oakplank/RevitMCP
- **РИСК СРЕДНИЙ:** Solo developer, нет лицензии
- Ограниченный функционал (6 tools, нет code_exec)
- Нет лицензии = юридический риск
- Зато самый свежий, автор активен
- Web UI с выбором модели — красивая фича, но не нужна для OpenClaw

### DTDucas/RevitMCPSDK
- **РИСК ВЫСОКИЙ для нас:** Это SDK, не готовое решение
- Проект мёртв (5 месяцев без обновлений)
- Нужно САМИМ писать весь MCP сервер и все tools
- Зато поддержка Revit 2020-2026

### shuotao/REVIT_MCP_study
- **РИСК СРЕДНИЙ:** Учебный проект, документация только на китайском
- Хорошая архитектура (WebSocket + TypeScript)
- Но не предназначен для production
- Нет формализованного расширения

### PiggyAndrew/revit_mcp
- **РИСК ВЫСОКИЙ:** 4 коммита, минимальный функционал
- Mock data fallback = проект может вообще не работать с реальным Revit

---

## 8. Рекомендация с обоснованием

### ЛУЧШИЙ ВЫБОР: mcp-server-for-revit-python (90 stars)

**Почему:**
1. **Самый активный проект** (push 2026-02-20, 42 коммита основного автора)
2. **Python = наш язык** — легко дописать tools, легко интегрировать
3. **execute_revit_code (IronPython)** — code_exec для произвольного кода в Revit
4. **Экспорт видов как изображения** — единственный с этой функцией
5. **Лучшая расширяемость:** добавить tool = создать 2 Python файла + перезагрузить pyRevit
6. **Множество транспортов:** stdio + SSE + streamable-http — для OpenClaw через mcporter
7. **Хорошая документация** с LLM.txt и пошаговыми инструкциями
8. **MIT лицензия** — никаких юридических рисков
9. **НЕ зависит от закрытых компонентов** (только pyRevit = open source)
10. **FastMCP** — современный Python MCP фреймворк

**Для OpenClaw + тендеры:**
- Подключаем через mcporter (stdio mode)
- Дописываем tools для MEP (create_ducts, create_pipes) — Python, без C#
- code_exec (IronPython) позволяет выполнять ЛЮБОЙ код = максимальная гибкость
- Экспорт видов = можно показывать AI что получилось

**Что нужно доработать:**
- Pending tools (create_line_based, create_surface_based, delete, modify) — взять из revit-mcp TS как референс
- MEP tools (трубы, воздуховоды) — написать по аналогии с existing tools
- Error handling — добавить транзакции Revit для безопасности

### ЗАПАСНОЙ ВАРИАНТ: revit-mcp (TS) экосистема (354 stars)

**Когда брать запасной:**
- Если pyRevit не установлен/не подходит
- Если нужна максимальная community поддержка (354 stars)
- Если баг send_code_to_revit будет исправлен

**Минусы запасного:**
- TypeScript + C# = два языка для поддержки
- 3 компонента вместо 2
- Нужен Visual Studio для C# DLL

### КОМБИНИРОВАННАЯ СТРАТЕГИЯ (рекомендуется)

```
OpenClaw (mcporter)
  |
  +-- mcp-server-for-revit-python (основной: tools + code_exec + view export)
  |     ↕ HTTP → pyRevit Routes → Revit
  |
  +-- Rvt_Docs_MCP (вспомогательный: документация Revit API для AI)
        ↕ stdio → Deno binary
```

Два MCP сервера одновременно:
1. **mcp-server-for-revit-python** — для взаимодействия с Revit
2. **Rvt_Docs_MCP** — чтобы AI не галлюцинировал API вызовы

### Что точно НЕ брать и почему

| Проект | Почему НЕТ |
|--------|-----------|
| **ZedMoster** | Закрытая зависимость xml.Revit — vendor lock-in |
| **DTDucas RevitMCPSDK** | SDK без tools, мёртв 5 месяцев, нужно ВСЁ писать самим |
| **PiggyAndrew** | 4 коммита, mock data, сырой прототип |
| **shuotao** | Учебный проект на китайском, не для production |
| **oakplank** | Нет лицензии, нет code_exec, ограниченный функционал |

---

## Приложение: Дополнительные наблюдения

### Multi-document поддержка
Ни один проект НЕ поддерживает работу с несколькими открытыми документами Revit одновременно. Все работают с `ActiveDocument`. Это ограничение Revit API ExternalEvent.

### Общие проблемы всех проектов
1. **Однопоточность Revit** — все решают через ExternalEvent или pyRevit Routes (одинаковый подход)
2. **Нет аутентификации** — все открывают TCP/HTTP без auth (security risk)
3. **Нет транзакций (rollback)** — если AI создал мусор, undo сложен
4. **Нет validation** — AI может передать невалидные координаты/параметры

### Тренд рынка
- Все проекты молодые (2025-2026)
- Экосистема mcp-servers-for-revit набирает обороты (354+195+90+48 stars)
- Python-путь (pyRevit) становится популярнее (проще для прототипирования)
- Большинство авторов из Китая/Тайваня — документация часто на CN

