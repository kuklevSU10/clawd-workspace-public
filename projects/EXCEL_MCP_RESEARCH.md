# Excel MCP Research

*Дата: 2026-02-24*
*Источники: GitHub Search (307 результатов "excel mcp"), web search, README анализ*

## Контекст

Строительная компания, тендеры. ВОР заказчика = Excel (до 50k строк, цвета, формулы).
Нужно: читать, записывать, форматировать. Windows, Excel установлен.
Уже есть: `openpyxl 3.1.5` + скилл `excel-cli` (sbroenne/mcp-server-excel).

---

## Топ репозитории

| # | Название | Stars | Язык | Тип | Windows | Нужен Excel | Ключевые фичи |
|---|---------|-------|------|-----|---------|-------------|----------------|
| 1 | [haris-musa/excel-mcp-server](https://github.com/haris-musa/excel-mcp-server) | 3,400 | Python | MCP Server (openpyxl) | ✅ Кросс-платформа | ❌ Нет | Чтение/запись, формулы, диаграммы, сводные, форматирование, 3 транспорта (stdio/SSE/HTTP) |
| 2 | [negokaz/excel-mcp-server](https://github.com/negokaz/excel-mcp-server) | 851 | Go/Node | MCP Server (xlsx + COM) | ✅ (COM только Win) | ⚠️ Для live-edit | Чтение/запись значений и формул, стили (border/font/fill), скриншоты листа, пагинация |
| 3 | [Lillard01/chatExcel-mcp](https://github.com/Lillard01/chatExcel-mcp) | 175 | Python | MCP Server (pandas+Go) | ✅ | ❌ Нет | 31 инструмент, формулы AST, визуализация Chart.js, двойной движок Python+Go, качество данных |
| 4 | [SylvianAI/sv-excel-agent](https://github.com/SylvianAI/sv-excel-agent) | 150 | Python | MCP + Agent Runner | ✅ | ⚠️ Для eval | ~30 инструментов, бенчмарки моделей, Slack бот, веб-демо |
| 5 | [yzfly/mcp-excel-server](https://github.com/yzfly/mcp-excel-server) | 83 | Python | MCP Server (pandas) | ✅ | ❌ Нет | Аналитика, фильтры, сводные, визуализация (matplotlib/seaborn), чтение CSV/JSON |
| 6 | [OfficeMCP/OfficeMCP](https://github.com/OfficeMCP/OfficeMCP) | 53 | Python | MCP Server (COM) | ✅ Only | ✅ Да | Все MS Office: Word/Excel/PPT/Visio/Project, RunPython(), COM через `Officer.Excel` |
| 7 | [sbroenne/mcp-server-excel](https://github.com/sbroenne/mcp-server-excel) | 33 | C#/.NET | MCP Server + CLI (COM) | ✅ Only | ✅ Да | **25 инструментов / 225 операций**: Power Query, DAX, VBA, PivotTables, Charts, форматирование, скриншоты |

> **Примечание:** qax-os/excelize (20.3k ⭐) — Go-библиотека для xlsx, НЕ MCP сервер. Не включена.

---

## Детали топ-3

### 1. haris-musa/excel-mcp-server (Python, openpyxl)

- **URL:** https://github.com/haris-musa/excel-mcp-server
- **Stars:** 3,400 (лидер с большим отрывом)
- **Установка:** pip install excel-mcp-server или uvx excel-mcp-server streamable-http
- **Транспорт:** stdio, SSE, streamable HTTP (порт 8017 по умолчанию)
- **Что умеет:**
  - Создание, чтение, модификация .xlsx файлов
  - Формулы, диаграммы (charts), сводные таблицы (pivot tables)
  - Условное форматирование, валидация данных
  - Работа с таблицами (Excel Tables), операции с листами
  - Кросс-платформенный (Windows/Linux/macOS)
- **Ограничения:**
  - ❌ Работает через openpyxl — НЕ видит живой Excel процесс
  - ❌ Не может управлять Power Query, VBA, DAX
  - ❌ Если файл открыт в Excel — будет конфликт блокировки
  - ❌ Не гарантирует сохранение сложного форматирования заказчика при перезаписи
  - ⚠️ Для нашего кейса (ВОР заказчика с цветами): openpyxl может ПОТЕРЯТЬ часть форматирования при save

### 2. negokaz/excel-mcp-server (Go/Node, xlsx + COM)

- **URL:** https://github.com/negokaz/excel-mcp-server
- **Stars:** 851
- **Установка:** 
px --yes @negokaz/excel-mcp-server (Node.js 20+)
- **Что умеет:**
  - Чтение/запись текстовых значений и формул
  - Создание листов, копирование листов
  - Создание таблиц (Excel Tables)
  - **Форматирование ячеек** (border, font, fill, numFmt, decimalPlaces) — ЦЕННО!
  - Пагинация (EXCEL_MCP_PAGING_CELLS_LIMIT=4000) — отлично для больших ВОР
  - 🪟 **Windows only:** Live editing открытого файла + скриншоты листов
  - Поддержка: xlsx, xlsm, xltx, xltm
- **Ограничения:**
  - Нет Power Query, VBA, DAX, PivotTables, Charts
  - Скромнее набор инструментов (7 tools) vs haris-musa
  - Нет визуализации данных
- **ПЛЮС для нас:** Может редактировать ОТКРЫТЫЙ файл в Excel (live editing) + стилизация

### 3. sbroenne/mcp-server-excel (.NET, COM — УЖЕ УСТАНОВЛЕН)

- **URL:** https://github.com/sbroenne/mcp-server-excel
- **Stars:** 33 (мало звёзд, но ВЫСШЕЕ качество)
- **Установка:** dotnet tool install --global Sbroenne.ExcelMcp.McpServer + CLI: dotnet tool install --global Sbroenne.ExcelMcp.CLI
- **Что умеет:**
  - **25 инструментов / 225 операций** — самый мощный набор
  - 🔄 Power Query (11 ops): M code, load destinations
  - 📊 Data Model/DAX (18 ops): measures, relationships
  - 🎨 Excel Tables (27 ops): lifecycle, filtering, sorting
  - 📈 PivotTables (30 ops): creation, fields, calculated members
  - 📉 Charts (26 ops): create, configure, series, formatting
  - 📝 VBA (6 ops): modules, execution, version control
  - 📋 Ranges (42 ops): values, formulas, **formatting**, validation, protection
  - 📸 Screenshots: снимки диапазонов/листов как PNG
  - 🪧 Window Management: показать/скрыть Excel
  - 🎨 Conditional Formatting: правила
  - 🎚️ Slicers: интерактивная фильтрация
  - 🧮 Calculation Mode: управление пересчётом
  - CLI режим: 64%% меньше токенов vs MCP server
- **Ограничения:**
  - ⚠️ Windows Only + Excel ОБЯЗАТЕЛЕН (COM interop)
  - ⚠️ Нужен эксклюзивный доступ к файлу (закрыть другие)
  - ⚠️ Desktop environment (не для серверов)
  - 33 звезды — маленькое сообщество
- **КРИТИЧЕСКИЙ ПЛЮС:** Это единственный сервер с ПОЛНЫМ контролем Excel через COM. 100%% безопасен (нативный API Excel). Уже установлен как скилл excel-cli.

---

