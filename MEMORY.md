# MEMORY.md - Long-Term Memory

## 2026-02-24 — КРИТИЧЕСКИЕ УРОКИ (исправлено через ChatGPT)

### Superwatch был ошибкой — НИКОГДА больше не создавать
Я создал `OpenClaw Superwatch` который каждые 10 сек проверял порт и перезапускал gateway.
Это **сломало систему**: конфликты экземпляров, `gateway restart timed out`, `disconnected 1006`.
**Правильно**: Task Scheduler `RestartCount=999, RestartInterval=PT1M` — и ничего больше.
**Запрещено**: PM2 + Task Scheduler + superwatch одновременно. Только ОДИН механизм.
**Безопасный перезапуск**: `openclaw gateway stop` → `openclaw gateway start` → `openclaw health`

### Скриншот экрана (рабочий метод)
```powershell
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$bmp = New-Object System.Drawing.Bitmap([System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Width, [System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Height)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen([System.Drawing.Point]::Empty, [System.Drawing.Point]::Empty, $bmp.Size)
$bmp.Save("C:\Users\kuklev.d.s\clawd\screenshot.png"); $g.Dispose(); $bmp.Dispose()
```
Затем: `image(image="...\screenshot.png", prompt="...")`

### mcporter: google-workspace установить глобально
Было: `npx -y @alanse/mcp-server-google-workspace` → скачивает пакет каждый раз (30-60 сек)
Стало: `mcp-server-google-workspace` (глобально установлен через `npm install -g`)

### git ветки — всегда проверять на какой ветке
Основная работа → ветка `main`. Эксперименты → `experiment/...`
Проверка: `git branch` перед любыми изменениями.

---

## 2026-02-16 - Birth and Migration

### Setup
- Migrated from OpenClaw to Clawdbot
- Created workspace at `C:\Users\kuklev.d.s\clawd`
- Established identity: **Опездол** (🚀)
- GitHub: kuklevSU10
- Repository: https://github.com/kuklevSU10/clawd-workspace (separate from OpenClaw)

### Migration Plan
**Transferred:**
- SOUL.md, USER.md, AGENTS.md philosophy
- Git repository structure
- Academic deep research capability
- Automation workflows

**Skipped:**
- ClawdTalk (voice calls)
- Social media agent
- OpenClaw-specific tools

**To Setup:**
- MCP server manager (mcporter equivalent)
- Git auto-commit cron
- Google Workspace integration
- Healthcheck via shell commands

### User Context
- **Господин** - architect/engineer
- Located in **Kansas, USA** (Central Time, UTC-6/UTC-5 DST)
- Communicates in Russian regardless of location
- Works with BIM/Revit, AutoCAD, 3ds Max
- Company (СУ-10) operates in Russia — all business data stays in Russian rubles/norms
- Prefers God Mode (proactive, no permission needed)
- Timezone: America/Chicago (Kansas, USA — Central Time)

### Decisions
- Repository will track entire workspace
- Daily logs in `memory/YYYY-MM-DD.md`
- This file for curated long-term insights
- Automated commits for transparency

---

## 2026-02-17 - Context Management Rules

### Создан FILE_INDEX.md
Индекс всех важных файлов с описанием когда к ним обращаться.
**Главное правило: читать файлы ситуативно, НЕ держать в контексте заранее.**

### Мои инструменты памяти
1. **memory_search** — семантический поиск по MEMORY.md и memory/*.md
2. **memory_get** — читать конкретные строки после поиска
3. **FILE_INDEX.md** — индекс файлов для быстрых ссылок
4. **CONTEXT-MANAGEMENT.md** — правила контроля контекста

### Правила контекст-менеджмента
- Файлы workspace injection (AGENTS, SOUL, USER, HEARTBEAT, TOOLS) — всегда в контексте
- Остальные файлы — читать ТОЛЬКО когда задача требует
- После использования — ссылаться, не копировать
- Большие файлы — читать частями (offset/limit)
- При контексте >100K — архивировать, резюмировать
- При контексте >150K — СТОП, чекпоинт

### Тендерный отдел
- `TENDER_DEPARTMENT.md` — главное руководство (16KB)
- `agents/masonry_norms.md` — нормы кладки (13KB)
- `agents/CALCULATION_PRINCIPLES.md` — формулы (3KB)
- `agents/PRICING_RULES.md` — правила цен (3KB)
- Агенты: Монолит (Виктор Бетонов), Кладка (Геннадий Каменев)

---

## 2026-02-18 — Тендерная система с агентами (КЛЮЧЕВОЙ ДЕНЬ)

### Что построили

**Архитектура агентов (железная):**
- Я = COORDINATOR. Только оркестрирую. Никогда не делаю работу сам.
- SONNET-AGENT = "Руки" (парсинг, обогащение, расценка, запись в Sheets)
- OPUS-AGENT = "Мозг" (проверяет каждый шаг, даёт ✅/❌ с подсказками)
- Данные передаются через ФАЙЛЫ, не через sessions_send

**Файлы каждого тендера:**
- `tenders/{тендер}_etap{N}/{раздел}/CHAIN_MEMORY.md` — ЧТО сделано
- `tenders/{тендер}_etap{N}/{раздел}/DECISIONS_LOG.md` — ПОЧЕМУ так решили (таблица 3 колонки)
- `tenders/{тендер}_etap{N}/{раздел}/WORK_LOG.md` — технический лог
- `tenders/{тендер}_etap{N}/{раздел}/opus_reviews/` — ревью Opus
- При новом этапе тендера: Copy-Item etap{N} → etap{N+1} (история сохраняется)

**Базовый портфель агента (читает при каждом старте):**
1. CHAIN_MEMORY.md — место в цепочке
2. company_specifics.md — правила компании
3. {section}-expert/SKILL.md — экспертный скилл (у ОБОИХ — Sonnet И Opus)
4. ENCYCLOPEDIA_FINAL.md — справочник по материалам

**Критические правила:**
- Один агент = одна атомарная задача (макс 7 tool calls)
- **ТОЛЬКО 1 РАЗДЕЛ ЗА РАЗ** — не запускать параллельно несколько разделов! (20 Feb 2026)
- Coordinator готовит БРИФ для Opus (не "читай файл" а вставляет данные в task)
- contextTokens = 1M в конфиге (был 200к — агенты падали)
- Timeout: лёгкая 600s, средняя 1500s, тяжёлая 3000s
- При abort → перезапуск с x5 timeout
- HEARTBEAT: каждый раз проверять sessions_list, поднимать упавших

### Что НЕ РАБОТАЛО и почему
- tool_use/tool_result разрыв → авто-компакция обрывала пары → API падал
- Opus без брифа → 90% контекста на чтение → не хватало на вывод
- Один агент на всё → abort по timeout, частичный результат
- contextTokens дефолт 200к → агенты падали при 20% заполненности

### Тендер ЖК Муза — текущий статус
- Папка: `tenders/muza_etap1/kladka/`
- 12 позиций кладки, 5063 м2
- Этапы 1-3 ✅ (ВОР, NB контекст, обогащение)
- Этап 4 ❌ (расценка AVR — цены без материала, нужен исправленный алгоритм)
- KSC 190мм (46% бюджета) — нет цены в AVR, нужна экспертная оценка
- Шахты 1.1.3.2 — КОНФЛИКТ: ПД=кирпич, ВОР=газобетон, RFI обязателен

### Знания накоплены
- `skills/kladka-expert/ENCYCLOPEDIA_FINAL.md` — 96KB, справочник по кладке
- `memory/orchestration_research.md` — исследование Opus по управлению агентами
- `memory/company_specifics.md` — правила тендерного отдела
- `skills/tender-pricing/AGENT_PORTFOLIO_TEMPLATE.md` — шаблон запуска агентов
- `.learnings/ERRORS.md` — зафиксированные ошибки и решения

### Интернет в работе
- НЕ используем для расценок (AVR база наш источник истины)
- Используем для поиска поставщиков
- Brave API нужен агентам для этого

### Следующие шаги системы
1. Настроить Brave API для агентов (поиск поставщиков)
2. Добавить AGENTS.md в каждый раздел тендера (по рекомендации Opus)
3. META_STATUS.md — дашборд всех тендеров
4. Исправить Этап 4 расценки AVR (алгоритм работа+материал)
5. Масштабировать на несколько тендеров параллельно

---

## 2026-02-21 — Google Sheets структура расценки + план монолита

### Структура листа "пример идеальный" (эталон расценки)

**Иерархия строк:**
- Главная позиция: F="Заказчик" → цвет #DDEBF6 (светло-голубой)
- Строка работы: F="раб" → цвет #F9CB9B (оранжевый/salmon)
- Строка материала: F="мат", E="основ"/"вспом" → цвет #9FC5E7 (голубой)

**Цвет применяется к колонкам:** B, C, D, G → AD (A, E, F — без заливки)
**Нет условного форматирования** — цвета хардкодированы через API batchUpdate

**Ключевые формулы:**
- S = R × S3 (объём × цена за ед.)
- Z = IFS(Y="";"..."; Y="не в ПУ"; ROUND(AA×0.03;2); Y="в ПУ"; "")
- AA = U + V× + W× + X× (полная стоимость)
- AB = SUBTOTAL(9;AB3:ABn) — итог раздела

**Y колонка:** "в ПУ" (в плановом укладе) / "не в ПУ" — управляет расчётом цены Z

**Инструмент:** tools/apply_colors.py — готов, применяет цвета через Google Sheets API
**Spreadsheet ID:** 12KPn73IuE0SE6S_jHvH6InTDbILfkn0EhjVpLrUHg-U

### Исправленный алгоритм AVR (кладка, урок из провала v1)
- НЕВЕРНО: брать первый sub_row с ценой → получаем только работу без материала
- ВЕРНО: work_price = строки без mat_type; material_price = SUM(price × coeff) для мат. строк
- НЕВЕРНО: конвертировать м3 → м2 через умножение на толщину
- ВЕРНО: проверить единицы записи AVR vs единицы ВОР, не конвертировать без нужды

### Монолит — главное отличие от кладки
- Единица: м3 (не м2)
- Каждая позиция → 3 пакета работ: ОПАЛУБКА + АРМИРОВАНИЕ + БЕТОНИРОВАНИЕ
- Коэфф. опалубки: стены=10 м2/м3, колонны=10 м2/м3, плиты=5-6 м2/м3
- Плотность армирования: плиты=80-120, стены=100-150, колонны=150-250 кг/м3
- Цены 2025: B25 работа+материал = 22000-32000 руб/м3 (плита)

### Файлы
- 	enders/PLAN_MONOLIT_CYCLE.md — полный план цикла монолита (новый файл)
- skills/monolit-expert/ENCYCLOPEDIA_MONOLIT.md — 66KB, готова
- 	ools/apply_colors.py — скрипт окраски через API


## 2026-02-23 — Revit + OpenClaw интеграция РЕАЛИЗОВАНА (за 3 часа!)

### Что построили
- **4 MCP сервера** через mcporter: revit-mcp (19), revit-docs (6), github (26), google-workspace (128) = **179 tools**
- pyRevit 6.1.0 + Routes Server на порту 48884
- Форк mcp-server-for-revit-python → kuklevSU10 с custom_tools/
- Свой revit-docs-mcp (Python FastMCP) — поиск по Revit API docs + наши энциклопедии
- 5 тендерных tools: bim_volumes, bim_to_vor, vor_vs_bim, bim_audit, bim_report

### Тесты на реальной модели ФХ_ADMK
- 26,548 элементов, 18,992 стены, 59 уровней
- code_exec: IronPython в Revit за 2-3 сек
- bim_volumes: ББ 1103.8 м3, перекрытия 521.6 м3
- docs search: 10 результатов для FilteredElementCollector, кэш 1.9мс

### Ключевые уроки
- pyRevit extension: `pyrevit extend ui` (не ручное копирование)
- default_enabled: True (иначе не загрузится)
- startup.py: sys.path.append(ext_dir) для импортов
- Routes: trailing slash обязателен (/status/ не /status)
- mcporter: абсолютные пути в args (cwd не работает)
- Python 3.14: pydantic-core не собирается, ставить без version pins

### Файлы проекта
- projects/revit-openclaw/MASTER_PLAN.md — план (1087 строк)
- projects/revit-openclaw/PROGRESS.md — трекер
- projects/revit-openclaw/mcp-server-for-revit-python/ — форк
- projects/revit-openclaw/revit-docs-mcp/ — наш docs MCP
- config/mcporter.json — конфиг с 4 серверами

### Что не работает (TODO)
- View export с кириллическими именами (URL encoding)
- search_library (нужны embeddings Building Coder Blog, ~$0.50)
- search_sdk (нужен CHM download)

---

## 2026-02-22 — Revit + OpenClaw интеграция (РЕШЕНИЕ ПРИНЯТО)

### Что решили
Господин одобрил интеграцию Revit с OpenClaw. Это стратегический проект.

### Архитектура
- **IFC офлайн** (IfcOpenShell) — для тендерных задач без Revit
- **MCP онлайн** (ZedMoster/revit-mcp) — для прямого управления Revit
- **AI как мозг** — между пользователем и Revit стоит AI, понимает контекст, фильтрует, группирует

### 20 инструментов запланировано (4 фазы)
- Группа 1: IFC офлайн — 6 инструментов (ifc_summary, ifc_volumes, ifc_materials, ifc_spaces, ifc_specifications, ifc_diff)
- Группа 2: MCP онлайн — 8 инструментов (revit_query, revit_audit, revit_colorize, revit_export_view, revit_create, revit_switch_doc, revit_code_exec, revit_norms_check)
- Группа 3: Тендерная интеграция — 4 инструмента (bim_to_vor, bim_to_sheets, vor_vs_bim, bim_report)
- Группа 4: Вспомогательные — 2 инструмента (dynamo_generator, revit_rag)

### Ключевой принцип
Пользователь пишет на естественном языке (''хочу кладочные стены'') -> AI понимает контекст -> MCP достаёт сырые данные -> AI фильтрует и выдаёт результат. MCP = руки, AI = мозги.

### Файлы
- research/revit-ai-integration.md — исследование GitHub (351 строк)
- research/revit-openclaw-plan.md — архитектурный план (593 строки)

### Следующие шаги
- Фаза 0: pip install ifcopenshell, тест на IFC файле
- Фаза 1: 4 базовых инструмента
- Далее по плану


## 2026-02-22 — ВОР + BIM верификация (РЕШЕНИЕ ПРИНЯТО)

### Что решили
Господин одобрил пайплайн верификации объёмов ВОР через BIM модель. Killer-фича тендерного отдела.

### Пайплайн (6 шагов)
1. Господин скидывает пустой ВОР заказчика (Excel, без объёмов)
2. AI анализирует структуру ВОР (позиции, разделы, единицы)
3. AI извлекает объёмы из BIM (IFC/MCP) и сопоставляет с позициями ВОР
4. AI находит элементы в BIM которых НЕТ в ВОР → рекомендует добавить
5. AI заполняет ВОР нашими объёмами из BIM → отдаёт Excel
6. Господин скидывает тот же ВОР но с объёмами заказчика → AI делает глубокий анализ расхождений с объяснением ПОЧЕМУ

### Ключевая ценность
- Находим пропущенные позиции ДО подачи тендера
- Проверяем объёмы заказчика через BIM (завышены/занижены)
- Анализируем ПРИЧИНЫ расхождений (проёмы, неполная модель, разные ревизии)
- Красные флаги: расхождение >3% требует проверки

### Что нужно доделать
- Маппинг ВОР позиций → IFC категории (один раз, потом переиспользуется)
- Скрипт извлечения объёмов из IFC по маппингу
- Скрипт сравнения BIM vs ВОР заказчика

### Компоненты (все есть)
- Парсинг ВОР Excel: openpyxl + AI (делали для Музы)
- Извлечение из BIM: IfcOpenShell / MCP
- Сопоставление: AI семантический матчинг
- Анализ расхождений: AI + энциклопедии по разделам


## 2026-02-23 — Правило контекста (ВАЖНО)

Контекст Господина = 1 000 000 токенов.
Предупреждать ТОЛЬКО при 900K+. До этого — молчать, работать спокойно.
/compact использовать только ПЕРЕД большими проектами с нуля — не гоняться за сжатием постоянно.

## 2026-02-23 � Phase 6 E2E ����� revit-openclaw (27/27 PASS) ?

### �������� ��������: IronPython WallType.Name �� ��������
� IronPython, getattr(te, 'Name', None) � 	e.Name �� �������� ��� WallType � ����������� ElementType ��������.
**�������: ������������ 	e.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString()**
��� �������� ������ ��� type names �� ���� ������������ (���������� 'Unknown').

### ��� �������� (Phase 6 hotfixes)
- _scan_engine.py, im_summary.py, im_search.py, im_volumes.py � SYMBOL_NAME_PARAM ������ te.Name
- im_query.py � ��������� 
everse_index (dict) ������ patterns (list) � _match_vor_name_to_pattern
- 
evit_mcp/colors.py � fallback ����� BuiltInCategory ��� ������� ������ Revit ("�����" vs "Walls")
- 
evit_mcp/views.py � URL-decode view_name � get_view route (bottle �� ����������� �������������)

### E2E ���������: 27/27 PASS
- G1 Status: PASS (get_revit_status, model_info, list_levels)
- G2 Views: PASS (list_revit_views, get_current_view_info, get_revit_view*)
- G3 Families: PASS (list_family_categories, list_families)
- G4 Catalog: PASS (bim_catalog � 77 ����� � ��������� �������!)
- G5 Volumes: PASS (bim_volumes � 77 ����� � ��������)
- G6 Search: PASS (bim_search, bim_query, bim_inspect, list_category_parameters*)
- G7 Analytics: PASS (bim_summary, bim_audit, bim_report)
- G8 VOR: PASS (bim_vor_generate, vor_vs_bim)
- G9 Links: PASS (list_linked_files, bim_catalog_linked*)
- G10 Export: PASS (bim_export_excel � �������� .xlsx ����)
- G11 Code: PASS (execute_revit_code, color_splash*, clear_colors*)
*= ����� ��������, �� ��������� ������� �� pyRevit Routes reload

### Pending pyRevit Routes reload
color_splash, clear_colors, list_category_parameters, get_revit_view � ����������� �������� � Extension ����� �� ������� reload � Revit (������ "Reload Scripts" � pyRevit Developer tab).

### ���� ������� revit-openclaw
- 18 MCP tools, ��� �������� �� �������� ������ ��_ADMK (26,548 ���������)
- 2 git repos: mcp-server-for-revit-python (����) + clawd-workspace
- 9 �������� � ������� Phase 0-6

## 2026-02-23 � Phase 6 Final: All Tools PASS

### Tools finalized (17/17 PASS)
- list_category_parameters (�����): PASS 67 params
- color_splash (����������): PASS 40s 2236 elements
- clear_colors: PASS
- get_revit_view {3D}: PASS 12KB PNG
- get_revit_view Cyrillic ("01 ���� +0,000"): PASS 35KB PNG

### Key fixes
- startup.py: clear sys.modules["revit_mcp.*"] ONCE before module imports (prevents stale cache between reloads)
- get_revit_view: rewritten via execute_code (bypasses URL encoding for Cyrillic names)
- main.py: revit_image_post() added for POST-based image export
- MCP server default timeout: 600s

### pyRevit quirk documented
Rapid double Reload Scripts corrupts pyRevit Routes AppDomain state (routes become empty). Fix: startup.py clears sys.modules cache each load. Recovery: full Revit restart.

## 2026-02-24 — HuggingFace skill (запомнить на будущее)

Когда будем обучать нейросеть — установить плагин:
```
/plugin install hugging-face-cli@huggingface/skills
```
- GitHub скиллов: https://github.com/huggingface/skills.git
- Cursor НЕ нужен — работаем без него
- Назначение: работа с HuggingFace (обучение/деплой моделей)
- Связано с будущим ML проектом: YOLO детекция стен/элементов на PDF чертежах (saztonov/takeoff)
- Установить ТОЛЬКО когда Господин скажет что начинаем ML проект

## 2026-02-25 — BIM-VOR система + технические уроки

### BIM-VOR проект запущен
Система автозаполнения ВОР объёмами из Revit. Проект: `projects/bim-vor/`.
Статус: section_23 DONE (фундаментная плита 1042м³ записана в Excel E86).
Детали: `memory/2026-02-25.md`

### Субагенты НЕ имеют MCP
Проверено — у субагентов нет MCP инструментов. Только: exec, Read, Write, Edit.
Revit из субагентов → HTTP POST `http://localhost:48884/revit_mcp/execute_code/`
Coordinator предзагружает BIM каталог через MCP → файл → агенты читают.

### IronPython критические паттерны
`print(json.dumps(result))` — вывод из IronPython (НЕ `output()`)
`from System.Collections.Generic import List as NetList` — для List[ElementId] (НЕ DB.List)
Полупрозрачность: `ogs.SetSurfaceTransparency(70)` + `view.SetElementOverrides`

### COM запись в Excel (живой файл)
`win32com.client.GetActiveObject("Excel.Application")` → найти wb по "2025-12-16" в имени
`wb.ActiveSheet.Cells(row, 5).Value = volume` — мгновенно видно в открытом Excel
Не нужно open/save/close — Excel сам управляет.

### Скриншот окна (десктоп)
`ctypes.windll.user32.PrintWindow(hwnd, dc, 2)` — работает даже для скрытых окон
Обычный CopyFromScreen НЕ работает (exec = другая десктоп-сессия, 800x600)
Revit вид: `doc.ExportImage(opts)` с `System.Collections.Generic.List`

### .gitignore временное удаление (для переноса секретов)
Паттерн: читаем → сохраняем backup → удаляем → git add -A → push → таймер восстанавливает
4 БД не поместились в GitHub (>100MB): avr.db, m29.db, materials.db, docs.db


## 2026-02-25 — BIM-VOR: уроки после QA Opus

### Element Allocation Registry — ОБЯЗАТЕЛЬНЫЙ паттерн
Без реестра секции пересекаются и считают элементы дважды.
Реестр: projects/bim-vor/results/element_allocations.json
Helpers: projects/bim-vor/bim_cache/section_expert_helpers.py
**ПРАВИЛО:** каждый Section Expert перед записью вызывает check_allocated(id).

### BIM-VOR модель — конкретные данные
Уровни: Level1=-0.15m (подземный), Level2=+3.75m, Level3=+7.65m, Level4=+11.55m
Стены 250мм бетон — НЕТ В МОДЕЛИ (row_114 = NOT_IN_MODEL)
Linked files: кровля + ПЧ — нет конструктивных элементов подземки

### Паттерн QA Opus → Fix Opus
Правильный workflow для сложных задач:
1. Запустить Sonnet-агентов (делают работу)
2. Запустить Opus QA (глубокий анализ)
3. Читать OPUS_REVIEW.md → создать план по P0/P1/P2
4. Запустить Opus Fix (исправляет критические баги)
5. Фиксировать уроки → обновлять helpers для будущих агентов
Этот цикл даёт качество 6.5→8+ на каждой итерации.

### IronPython — зафиксированные паттерны (см. memory/2026-02-25.md)
System.Collections.Generic.List — НЕ DB.List
WALL_ATTR_WIDTH_PARAM × 304.8 = мм
linked files: link.GetLinkDocument() → может вернуть None (не загружен)
