# OPUS BRAINSTORM: Критический анализ плана реструктуризации
**Дата:** 2026-02-24 | **Модель:** Claude Opus 4.6 | **Режим:** Ultrathinking

---

## 0. АУДИТ ТЕКУЩЕГО СОСТОЯНИЯ (перед критикой)

Прежде чем критиковать план, зафиксируем **факты**, а не допущения:

### Реальные цифры (проверено)
| Файл | Строк | Размер |
|------|--------|--------|
| AGENTS.md | 459 | 24.5 KB |
| TOOLS.md | 356 | 17.9 KB |
| MEMORY.md | 383 | 23.4 KB |
| HEARTBEAT.md | 158 | 10.5 KB |
| SOUL.md | 47 | 2.4 KB |
| IDENTITY.md | 20 | 0.5 KB |
| USER.md | 23 | 0.8 KB |
| **ИТОГО** | **1446** | **~80 KB** |

**Оценка в токенах:** ~25-35K токенов (смешанный русский/английский ≈ 2.5-3 chars/token).

### MCP текущее состояние
**mcporter.json содержит ТОЛЬКО 2 сервера:** revit-mcp + revit-docs.
Остальные (github, filesystem, postgres, google-workspace) упоминаются в TOOLS.md как "available" но **НЕ подключены**.

**Критический вопрос:** Если сейчас активны только 2 MCP сервера (~28 tools), откуда "71 MCP инструмент"?
Варианты: (a) это было до trimming, (b) считаются встроенные OpenClaw tools, (c) план на будущее когда подключим google-workspace.

### Масштаб проблемы
- **Overhead на каждый prompt:** ~30-40K токенов (system files + tool defs)
- **При 1M контексте:** это 3-4% — **не критично** для контекста
- **НО:** каждый heartbeat (48/день), каждый spawn, каждое сообщение платит этот overhead
- **Cost impact:** ~$0.30-0.50/день при текущих ценах Sonnet

**Вывод:** Проблема реальна, но она скорее в **качестве** (tool confusion, размытый контекст) чем в **количестве** токенов.


---

## ЭТАП 1: ДЫРЫ И РИСКИ

### 1.1 КРИТИЧЕСКАЯ ДЫРА: MCP — глобальный, не сессионный

**Это самая серьёзная проблема всего плана.**

mcporter.json — **единый конфиг для всего процесса OpenClaw**. Когда mode.ps1 переключает домен:
- Главная сессия получает новые tools ✅
- ВСЕ активные субагенты **тоже теряют** старые tools ❌
- Параллельные субагенты с разными доменами **невозможны** ❌

**Сценарий краша:**
1. Coordinator запускает TENDER-субагента (google-workspace tools)
2. Господин пишет "покажи модель в Revit"  
3. Coordinator переключает на BIM → mcporter restart
4. TENDER-субагент теряет все google-workspace tools → fail

**Почему план этого не покрывает:**
План говорит "блокируется при активных субагентах" — но это означает, что **Господин не сможет переключить домен пока работает субагент**. А субагенты могут работать 20-50 минут. Это неприемлемо.

**Вывод:** Domain switching через MCP restart **несовместим** с параллельными субагентами. Это фундаментальный архитектурный конфликт.

### 1.2 Детекция домена — ложные срабатывания

"Я детектирую домен из сообщения → молча переключаю MCP"

Проблемы:
- **Кросс-доменные запросы:** "Сравни ВОР с моделью Revit" → BIM+TENDER. Plan покрывает combo mode, но что если combo mode ещё не запущен? 5 секунд переключения.
- **Неоднозначные запросы:** "Открой файл проекта" → DEV (github)? BIM (Revit)? OPS (filesystem)?
- **Ложное переключение:** "Расскажи про кладку" → BIM? Или просто вопрос не требующий tools?
- **Молчаливое переключение опасно:** Господин не знает что MCP перезапущен. Если перезапуск упал — молчаливый fail.

### 1.3 Гонка состояний при переключении

Последовательность mode switch:
1. Детекция домена из сообщения
2. Запуск mode.ps1 → перезапись mcporter.json
3. Перезапуск mcporter → 5 секунд
4. Использование tools

**Что если:**
- mcporter не запустился (порт занят, Python ошибка)?
- Перезапуск занял 15 секунд вместо 5?
- Пользователь прислал второе сообщение во время switch?
- MCP сервер запустился но ещё не зарегистрировал все tools?

Нет health-check, нет retry, нет fallback. Система предполагает happy path.

### 1.4 HEARTBEAT.md содержит 70% мусора

Текущий HEARTBEAT.md (158 строк) — **конкретные завершённые задачи**:
- "monolit-expert ЗАВЕРШЁН ✅" — зачем это в каждом heartbeat?
- Таблица обогащения энциклопедий — завершена 5 дней назад
- "ВОР расценка ЗАВЕРШЕНА" — археологический артефакт

**Реальная проблема не в "сокращении 158→30 строк", а в том что никто не чистит завершённые задачи.** Если добавить гигиену (чистка ✅ задач), HEARTBEAT.md будет 30-40 строк и без реструктуризации.

### 1.5 MEMORY.md — разбивка создаёт новую проблему

Plan: разбить MEMORY.md (383 строк) на:
- MEMORY.md (100 строк, ядро)
- memory/bim_memory.md
- memory/tender_memory.md
- memory/dev_memory.md

**Проблемы:**

a) **MEMORY.md инжектируется ВСЕГДА.** 100 строк ядра — ОК. Но доменные файлы нужно читать вручную (tool call). Это:
   - +1 tool call на старте каждой сессии
   - Субагенты должны сами решать какой файл читать (а они не знают свой "домен")
   - Кросс-доменные знания теряют видимость

b) **memory_search уже ищет по всем файлам в memory/.** Если доменная память в memory/, она уже searchable. Нет нужды в специальной структуре — достаточно **хорошего именования** файлов.

c) **Что за "доменная" память?** Тендерные уроки часто применимы к BIM и наоборот. Жёсткое разделение по доменам — это **ложная категоризация**. Лучше: тематические теги внутри единого MEMORY.md.

### 1.6 Комбинаторный взрыв режимов

4 домена → возможные комбинации:
- ops (базовый)
- bim, tender, dev
- bim+tender, bim+dev, tender+dev
- bim+tender+dev (= всё включено)

Итого **8 режимов**. При 10 доменах → 1024 комбинации. Скрипт mode.ps1 должен знать каждую комбинацию серверов. Это **не масштабируется**.

### 1.7 Файловая система DEV — ложная привязка

filesystem MCP (14 tools) отнесён к DEV домену. Но файловые операции нужны ВЕЗДЕ:
- BIM: прочитать .ifc файл, проверить размер модели
- TENDER: прочитать Excel файл с ВОР
- OPS: организовать файлы, чистка

**НО** — OpenClaw имеет встроенные Read/Write/Edit/exec tools, которые покрывают 90% файловых операций. filesystem MCP добавляет: search, move, directory listing — полезно но не критично.

**Вывод:** filesystem MCP — скорее кандидат в OPS (всегда активен) или вообще в "always on" слой.

### 1.8 Субагенты и workspace injection

План говорит: "Coordinator явно вставляет domain context в task промпт"

Но субагенты **уже получают** все инжектированные файлы (AGENTS.md, TOOLS.md, etc). Если эти файлы содержат "прочитай context/bim.md при BIM задачах" — субагент это увидит и прочитает. **Явная вставка в task = дублирование** если файлы уже содержат инструкции.

Правильный подход: AGENTS.md содержит правила маршрутизации, субагент сам определяет свой домен из task description и читает нужный context файл.

### 1.9 "~5 секунд" — оптимистичная оценка

MCP restart = mcporter kill + mcporter start + servers init + tool registration.

Реальные времена:
- mcporter stop: ~0.5 сек
- mcporter start: ~1 сек
- revit-mcp Python start: ~2-3 сек (import time)
- revit-mcp подключение к pyRevit Routes: ~1-2 сек (HTTP check)
- google-workspace MCP start: ~2-3 сек (OAuth token refresh)
- Tool registration: ~0.5 сек

**Реалистичная оценка:** 5-8 секунд для BIM, 4-6 секунд для TENDER, 8-12 секунд для combo modes.

И это **при идеальных условиях**. Если pyRevit Routes не отвечает — timeout 30+ сек.

### 1.10 Скрытый риск: потеря MCP state при switch

Некоторые MCP серверы хранят state (сессионные подключения, кэши):
- revit-mcp: кэшированные данные о модели
- google-workspace: OAuth сессия, open spreadsheet handles

При mode switch **весь state теряется**. При возврате в домен — cold start:
- revit-mcp заново кэширует модель (~10 сек)
- google-workspace заново авторизуется

Это **невидимый overhead** который план не учитывает.

---

## ЭТАП 2: УЛУЧШЕНИЯ И ИДЕИ

### 2.1 АЛЬТЕРНАТИВА MCP SWITCHING: "Always-On Slim"

Вместо переключения доменов — **постоянно держать все серверы, но оптимизировать их:**

**Концепция:**
- revit-mcp (18 tools) — всегда активен
- revit-docs (10 tools) — всегда активен  
- github (26 tools) — всегда активен
- filesystem (14 tools) — всегда активен
- postgres (1 tool) — всегда активен

Итого: ~69 tools. При ~200 токенов/tool = ~14K токенов overhead. При 1M контексте = 1.4%.

**google-workspace** (128 tools) — это единственный "тяжёлый" сервер. Его подключаем по запросу (tender mode on/off). Не 4 домена, а **бинарный переключатель**: +google-workspace / -google-workspace.

**Преимущества:**
- Нет комбинаторного взрыва (2 режима вместо 8)
- Параллельные субагенты работают (BIM + DEV одновременно)
- Единственный switch — когда нужен google-workspace
- Всегда есть fallback на базовые tools

### 2.2 Tool Description Optimization (бесплатное улучшение)

Проблема "tool confusion" решается не удалением tools, а **улучшением описаний:**

`
❌ ПЛОХО: "bim_search: Search BIM model"
✅ ХОРОШО: "bim_search: [REVIT-ONLY] Search elements in Revit model by category/parameter. NOT for files or web."
`

Добавить **domain tags** в начало каждого tool description:
- [REVIT] — BIM tools
- [GOOGLE] — Workspace tools
- [GITHUB] — Dev tools

Model будет лучше фильтровать irrelevant tools. **Zero cost, immediate benefit.**

### 2.3 Layered System Files (вместо domain context files)

Вместо slim AGENTS.md + domain context files, использовать **layered architecture**:

**Layer 0 — Always Injected (OpenClaw limitation):**
- AGENTS.md (60 строк): ТОЛЬКО самые критичные правила + "Read context/{domain}.md for domain-specific rules"
- SOUL.md (47 строк): без изменений (уже компактен)
- IDENTITY.md (20 строк): без изменений
- USER.md (23 строк): без изменений
- TOOLS.md (50 строк): ТОЛЬКО "какие MCP доступны + Read tools/{server}.md for details"
- HEARTBEAT.md (30 строк): ТОЛЬКО текущие активные задачи, zero history
- MEMORY.md (80 строк): ядро + ссылки на daily notes

**Layer 1 — Read on Demand (1 tool call):**
- context/bim.md — BIM rules, patterns, Revit specifics
- context/tender.md — тендерные правила, роли, пайплайн
- context/dev.md — dev workflow, git conventions
- context/ops.md — ops rules, checkpoint protocol
- memory/bim_lessons.md, memory/tender_lessons.md etc.

**Layer 2 — Read When Needed (deep context):**
- tenders/_shared/lessons.md
- projects/revit-openclaw/REVIEW_OPUS_V2.md
- skills/*/SKILL.md

**Экономия Layer 0:** 1446 → ~310 строк = **~1136 строк меньше** в каждом prompt.
**Layer 1 cost:** 1 tool call + ~200-300 строк прочитанных = amortized over session.

### 2.4 Health-Check Protocol для MCP

Перед и после любого MCP switch:

`powershell
# tools/mcp-health.ps1
function Test-McpServer {
    param([string])
    
    # 1. Проверить что mcporter process alive
     = Get-Process mcporter -ErrorAction SilentlyContinue
    if (!) { return @{ok=False; error="mcporter not running"} }
    
    # 2. Проверить что server зарегистрирован
     = mcporter status --json | ConvertFrom-Json
     = .servers | Where-Object { .name -eq  }
    if (!) { return @{ok=False; error="server not registered"} }
    
    # 3. Проверить что server responsive (ping tool)
    # Каждый MCP сервер должен иметь health/ping tool
    return @{ok=True; server=; tools=.toolCount}
}
`

**Правило:** НЕ использовать tools пока health-check не пройден. При fail — retry 2x, потом fallback в OPS mode.

### 2.5 Graceful Degradation Pattern

Если MCP switch fails или server недоступен:

**Tier 1 — Full Mode:** Все запрошенные MCP серверы работают → нормальная работа.
**Tier 2 — Degraded:** Некоторые серверы недоступны → работать с тем что есть + предупредить пользователя.
**Tier 3 — OPS Only:** Все MCP серверы упали → только built-in tools (Read/Write/exec/browser) → всё ещё полезен.

`
При переключении домена:
1. Попытка switch → health-check
2. Если OK → работаем
3. Если FAIL → сообщить: "MCP {server} не отвечает. Работаю в degraded mode. Доступны: {list}"
4. Продолжать с доступными tools
5. Retry в фоне (через exec background)
`

### 2.6 Mode State File (вместо implicit state)

Текущий режим должен быть **явным**, а не implicit:

`json
// tools/mode-state.json
{
  "currentMode": "bim",
  "activeSince": "2026-02-24T11:00:00Z",
  "activeServers": ["revit-mcp", "revit-docs"],
  "lastSwitch": "2026-02-24T10:55:00Z",
  "switchReason": "user requested BIM work",
  "healthStatus": {
    "revit-mcp": "ok",
    "revit-docs": "ok"
  },
  "blockedBy": null
}
`

**Зачем:**
- Любой агент может прочитать текущий режим
- Health status виден без проверки
- Debug: почему переключили? когда?
- Coordinator знает какие tools доступны субагентам

### 2.7 "Warm Standby" для MCP серверов

Вместо kill→restart, использовать **suspend/resume** паттерн (если mcporter поддерживает):

Идея: все MCP серверы всегда запущены, но mcporter **скрывает** их tools от клиента.
- "BIM mode" = expose revit-mcp + revit-docs tools, hide google-workspace
- "TENDER mode" = expose google-workspace, hide revit-mcp

**Если mcporter не поддерживает tool filtering** (вероятно), реализовать через прокси:
- Тонкий MCP прокси между OpenClaw и mcporter
- Прокси фильтрует tool list по текущему mode-state.json
- Серверы остаются живыми, state сохраняется

**Реализуемость:** Средняя. Требует написания MCP proxy (~200 строк Python). Но даёт instant switching (0 секунд вместо 5-8) и сохранение state.

### 2.8 Smart Domain Detection (улучшенный алгоритм)

Вместо простого keyword matching:

`python
DOMAIN_SIGNALS = {
    "bim": {
        "keywords": ["revit", "модель", "стена", "уровень", "ifc", "bim", "элемент"],
        "tool_patterns": ["bim_*", "revit_*", "colorize_*"],
        "file_patterns": ["*.rvt", "*.ifc", "*.nwc"],
        "weight": 0  # accumulate
    },
    "tender": {
        "keywords": ["вор", "смета", "расценка", "тендер", "sheets", "excel", "ведомость"],
        "tool_patterns": ["google_*", "sheets_*"],
        "file_patterns": ["*.xlsx", "ВОР*"],
        "weight": 0
    },
    # ...
}

def detect_domain(message: str) -> tuple[str, float]:
    """Returns (domain, confidence). If confidence < 0.6, don't switch."""
    # 1. Check explicit markers: "mode:bim" or "/bim"
    # 2. Keyword scoring
    # 3. Recent context (last 3 messages)
    # 4. Return highest-scoring domain with confidence
    pass
`

**Ключевые правила:**
- **Confidence threshold:** Не переключать если confidence < 0.6
- **Explicit override:** /bim, /tender, /dev — принудительное переключение
- **Sticky mode:** Остаёмся в текущем домене если новое сообщение ambiguous
- **User confirmation:** При низкой confidence: "Нужны BIM tools для этого. Переключить?"

### 2.9 Масштабирование на 10+ доменов

Текущий план не масштабируется. Вот что масштабируется:

**Registry Pattern:**
`json
// tools/domain-registry.json
{
  "domains": {
    "bim": {
      "servers": ["revit-mcp", "revit-docs"],
      "context": "context/bim.md",
      "memory": "memory/bim_lessons.md",
      "keywords": ["revit", "bim", "модель"],
      "priority": 2
    },
    "tender": {
      "servers": ["google-workspace"],
      "context": "context/tender.md",
      "memory": "memory/tender_lessons.md", 
      "keywords": ["вор", "смета", "тендер"],
      "priority": 1
    },
    // Easy to add new domains:
    "ml": {
      "servers": ["huggingface-mcp"],
      "context": "context/ml.md",
      "memory": "memory/ml_lessons.md",
      "keywords": ["yolo", "model", "train", "inference"],
      "priority": 3
    }
  },
  "always_on": ["filesystem"],
  "max_concurrent": 3
}
`

**mode.ps1 читает registry** вместо hardcoded logic → добавление домена = добавление JSON записи.

### 2.10 Субагенты: Domain Declaration Pattern

Проблема: субагенты не знают какие tools им доступны.

**Решение:** Каждый субагент при старте:
1. Читает 	ools/mode-state.json → знает текущий mode
2. Если нужные tools недоступны → сообщает Coordinator: "Мне нужен google-workspace но текущий mode = bim"
3. Coordinator решает: switch (если нет конфликтов) или queue (если есть)

**Template для task:**
`
[DOMAIN: tender]
[REQUIRED_TOOLS: google_sheets_*, google_docs_*]
[FALLBACK: exec python scripts for Sheets API]
Задача: ...
`

Субагент видит [DOMAIN: tender] и [REQUIRED_TOOLS] → проверяет mode-state → если mismatch, использует fallback.

---

## ЭТАП 3: ПРИОРИТИЗАЦИЯ

### Матрица ROI (Усилия vs Выигрыш)

| Действие | Усилия | Выигрыш | ROI | Обязательно? |
|----------|--------|---------|-----|-------------|
| Чистка HEARTBEAT.md (удалить ✅ задачи) | 5 мин | -128 строк | ★★★★★ | ДА |
| Slim AGENTS.md (core + ссылки на context/) | 2 часа | -399 строк | ★★★★★ | ДА |
| Slim TOOLS.md (server list + ссылки) | 1 час | -306 строк | ★★★★★ | ДА |
| Trim MEMORY.md (ядро 100 строк) | 1 час | -283 строк | ★★★★ | ДА |
| Tool description tags [REVIT]/[GOOGLE] | 30 мин | quality++ | ★★★★ | ДА |
| context/ directory с доменными файлами | 2 часа | on-demand loading | ★★★★ | ДА |
| mode-state.json (explicit state) | 30 мин | debuggability | ★★★ | Желательно |
| domain-registry.json | 1 час | scalability | ★★★ | Желательно |
| mode.ps1 (binary: +/-google-workspace) | 2 часа | tool filtering | ★★★ | Желательно |
| Health-check protocol | 2 часа | reliability | ★★ | Желательно |
| MCP proxy для tool filtering | 8 часов | instant switch | ★★ | НЕТ (v2) |
| Smart domain detection | 4 часа | auto-switching | ★★ | НЕТ (v2) |
| Domain-aware субагенты | 4 часа | parallel domains | ★ | НЕТ (v2) |
| Full 4-domain switching | 6 часов | domain isolation | ★ | НЕТ (опасно) |

### Что ОБЯЗАТЕЛЬНО (Phase 1)

**Суммарный выигрыш: ~1116 строк из injected files = 77% уменьшение.**

1. **Чистка HEARTBEAT.md** — удалить всё ✅, оставить только BOOT RECOVERY + активные задачи + правила heartbeat
2. **Slim AGENTS.md** — вынести доменные правила в context/, оставить universal rules
3. **Slim TOOLS.md** — вынести детали серверов, оставить registry + quick reference
4. **Trim MEMORY.md** — оставить core memories, вынести domain-specific в memory/
5. **Tool description tags** — добавить [REVIT], [GOOGLE], [GITHUB] в MCP tool names/descriptions

### Что ЖЕЛАТЕЛЬНО (Phase 2)

6. context/ directory с доменными файлами
7. mode-state.json для explicit mode tracking
8. domain-registry.json для scalable domain config
9. Binary switch: mode.ps1 +tender / mode.ps1 -tender

### Что ОТЛОЖИТЬ (Phase 3 / v2)

10. MCP proxy (tool filtering без restart)
11. Smart domain detection
12. Domain-aware субагенты
13. Full N-domain switching

### От чего ОТКАЗАТЬСЯ

- **4-domain MCP switching** — слишком сложно, слишком рискованно, несовместимо с параллельными субагентами. Заменить на binary switch (google-workspace on/off).
- **Автоматическая детекция домена из текста** в v1 — слишком много false positives. Заменить на explicit commands (/bim, /tender) + sticky mode.
- **Domain-specific memory files** — memory_search уже ищет по всему memory/. Достаточно тематического именования файлов, не нужна жёсткая structure.

---

## ЭТАП 4: ИТОГОВЫЙ УЛУЧШЕННЫЙ ПЛАН

### Философия: "Slim Core + Lazy Load + Binary Switch"

Вместо 4 доменов с MCP switching → **тонкие injected файлы + on-demand context + бинарный переключатель для единственного тяжёлого MCP сервера (google-workspace).**

### Фаза 0: Гигиена (30 минут, zero risk)

**0.1 Чистка HEARTBEAT.md**
- Удалить ВСЕ секции с ✅ (энциклопедии, ночные агенты, VOR расценка)
- Оставить: BOOT RECOVERY, WATCHDOG rules, Context Monitoring, периодические задачи
- Результат: 158 → ~40 строк

**0.2 Чистка мусора**
`powershell
# Удалить sessions .jsonl.deleted файлы
Get-ChildItem -Path "C:\Users\kuklev.d.s\clawd" -Filter "*.jsonl.deleted" -Recurse | Remove-Item
# Удалить старые checkpoints > 7 дней
python tools/ops.py checkpoint cleanup --older-than 7d
`

**0.3 Ревизия MEMORY.md**
- Удалить дубликаты (одна и та же информация в разных секциях)
- Удалить outdated entries (старше 14 дней без relevance)
- Добавить даты к entries для будущей ротации
- Результат: 383 → ~120-150 строк (без потери ценной информации)

**Checkpoint 0:** Сохранить бэкап текущих файлов в ackups/pre-restructuring/

### Фаза 1: Тонкие Injected Files (2-3 часа, low risk)

**1.1 Создать context/ directory**
`
clawd/
  context/
    bim.md        — BIM rules, Revit specifics, IronPython patterns
    tender.md     — тендерный пайплайн, роли, правила ценообразования
    dev.md        — git workflow, PR conventions, CI rules
    ops.md        — checkpoint protocol, субагент rules, watchdog details
`

**Каждый файл = self-contained domain context (~100-200 строк).** Агент читает нужный файл через 1 tool call.

**1.2 Slim AGENTS.md: 459 → 60 строк**

Оставить:
- First Run protocol (5 строк)
- Every Session checklist (10 строк)
- Memory rules (15 строк)  
- Safety (5 строк)
- Context routing: "For domain-specific rules, read context/{domain}.md" (5 строк)
- Subagent rules: max 7 tool calls, incremental writes (10 строк)
- Quality gates (5 строк)

Вынести в context/ops.md:
- Checkpoint protocol details
- Tender department roles
- Coordinator rules
- Subagent templates
- Философия работы details

**1.3 Slim TOOLS.md: 356 → 50 строк**

Оставить:
- ops.py quick reference (10 строк)
- MCP server list with 1-line descriptions (15 строк)
- Critical rules: PowerShell + Python encoding (10 строк)
- Browser CDP endpoint (5 строк)
- "For server details, read context/tools/{server}.md" (5 строк)

Вынести:
- Detailed server descriptions → context/tools/revit-mcp.md, context/tools/google-workspace.md etc.
- Skill descriptions → остаются в skill SKILL.md files (уже есть)
- Infrastructure details → context/ops.md

**1.4 Slim HEARTBEAT.md: 158 → 30-35 строк** (уже выполнено в фазе 0.1)

**Checkpoint 1:** 
`ash
python tools/ops.py checkpoint save --project restructuring --label "Phase 1 done: slim files" \
  --done "AGENTS 459->60, TOOLS 356->50, HEARTBEAT 158->35, MEMORY 383->120" \
  --next "Phase 2: MCP binary switch"
`

**Метрика успеха:** Total injected lines: 1446 → ~340 = **76% reduction.**


### Фаза 2: MCP Binary Switch + Tool Optimization (4-6 часов, medium risk)

**Цель:** Вместо 4 доменов с MCP restart — единственный бинарный переключатель для google-workspace (128 tools). Все остальные серверы — always-on.

**2.1 Always-On MCP Config**

Базовый mcporter.json (ПОСТОЯННЫЙ, никогда не меняется):
```json
{
  "servers": [
    {"name": "revit-mcp", "autoStart": true},
    {"name": "revit-docs", "autoStart": true},
    {"name": "github", "autoStart": true},
    {"name": "filesystem", "autoStart": true},
    {"name": "postgres", "autoStart": true}
  ]
}
```

Итого: ~69 tools. Overhead: ~14K tokens (1.4% при 1M контексте). **Приемлемо.**

**2.2 Google-Workspace Toggle Script**

```powershell
# tools/gws-toggle.ps1
param(
    [Parameter(Mandatory)][ValidateSet("on","off")][string]$Action
)

$stateFile = "$PSScriptRoot/mode-state.json"
$state = Get-Content $stateFile | ConvertFrom-Json

if ($Action -eq "on") {
    mcporter add google-workspace --config ./configs/gws-server.json
    $state.googleWorkspace = "active"
    $state.lastSwitch = (Get-Date -Format o)
    $state.switchReason = "tender mode activated"
} else {
    mcporter remove google-workspace
    $state.googleWorkspace = "inactive"
    $state.lastSwitch = (Get-Date -Format o)
    $state.switchReason = "tender mode deactivated"
}

# Health check
Start-Sleep -Seconds 3
$health = mcporter status --json | ConvertFrom-Json
$state.healthStatus = @{}
foreach ($s in $health.servers) {
    $state.healthStatus[$s.name] = if ($s.connected) { "ok" } else { "error" }
}

$state | ConvertTo-Json -Depth 3 | Set-Content $stateFile
Write-Output "Google Workspace: $Action | Active servers: $($health.servers.Count)"
```

**Использование агентом:**
- `/tender` или `/gws on` — включить google-workspace (128 tools добавляются)
- `/gws off` — выключить (128 tools убираются)
- Без команды — всё остальное работает БЕЗ переключений

**2.3 mode-state.json (Source of Truth)**

```json
{
  "coreMode": "always-on",
  "googleWorkspace": "inactive",
  "activeServers": ["revit-mcp", "revit-docs", "github", "filesystem", "postgres"],
  "totalTools": 69,
  "activeSince": "2026-02-24T11:00:00Z",
  "lastSwitch": null,
  "switchReason": null,
  "healthStatus": {
    "revit-mcp": "ok",
    "revit-docs": "ok",
    "github": "ok",
    "filesystem": "ok",
    "postgres": "ok"
  }
}
```

При включении google-workspace:
- `googleWorkspace` → `"active"`
- `activeServers` += `"google-workspace"`
- `totalTools` → 197

**2.4 Tool Description Tags (zero cost, high value)**

Обновить описания ВСЕХ MCP инструментов, добавив domain prefix:

| До | После |
|----|-------|
| `bim_search: Search BIM model` | `bim_search: [REVIT] Search elements in Revit model by category/parameter` |
| `bim_catalog: List BIM categories` | `bim_catalog: [REVIT] List available BIM categories with element counts` |
| `google_sheets_read: Read spreadsheet` | `google_sheets_read: [GOOGLE] Read data from Google Sheets spreadsheet` |
| `gh_pr_list: List pull requests` | `gh_pr_list: [GITHUB] List pull requests with filters` |

Это помогает модели:
- Не вызывать BIM tools для тендерных задач
- Не вызывать Google tools для Revit задач
- Быстрее фильтровать relevant tools из 69-197 доступных

**Реализация:** Изменить description строки в server definition файлах каждого MCP сервера.
Время: 30-60 минут. Risk: нулевой.

**2.5 Graceful Degradation Implementation**

В mode-state.json добавить поле `degradedServers`. При старте / переключении:

```python
# tools/health_check.py
import json, subprocess, time

def check_all_servers():
    state = json.load(open('tools/mode-state.json'))
    for server in state['activeServers']:
        try:
            result = subprocess.run(
                ['mcporter', 'ping', server], 
                timeout=5, capture_output=True
            )
            state['healthStatus'][server] = 'ok' if result.returncode == 0 else 'degraded'
        except subprocess.TimeoutExpired:
            state['healthStatus'][server] = 'timeout'
        except Exception as e:
            state['healthStatus'][server] = f'error: {str(e)}'
    
    state['degradedServers'] = [
        s for s in state['activeServers'] 
        if state['healthStatus'].get(s) != 'ok'
    ]
    json.dump(state, open('tools/mode-state.json', 'w'), indent=2)
    return state
```

Агент при старте читает mode-state.json:
- Если `degradedServers` не пустой → предупреждает: "Серверы {list} недоступны, работаю в degraded mode"
- Если нужный tool в degraded сервере → fallback на exec/browser
- Heartbeat watchdog пингует серверы каждые 30 минут → обновляет healthStatus

**Checkpoint 2:**
```bash
python tools/ops.py checkpoint save --project restructuring --label "Phase 2 done: binary switch + health" \
  --done "Always-On config, gws-toggle.ps1, mode-state.json, tool tags, health_check.py" \
  --next "Phase 3: context directory + domain detection"
```

**Метрика успеха:**
- MCP switch: 4 домена × 8 комбинаций → **1 бинарный переключатель** (on/off)
- Switch time: 5-12 сек → 3-5 сек (только google-workspace)
- Параллельные субагенты: BIM + DEV + OPS работают одновременно ✅
- Tool confusion: domain tags снижают на ~30-50% (измеримо по ошибочным tool calls)


### Фаза 3: Context Directory + Domain Intelligence (3-4 часа, low risk)

**Цель:** Создать структурированный context/ directory для on-demand domain knowledge. Настроить domain declaration pattern для субагентов.

**3.1 Создание context/ directory**

```
clawd/
  context/
    bim.md          # ~150 строк: Revit API patterns, IronPython rules, 
                    # model inspection workflow, BIM category map
    tender.md       # ~120 строк: тендерный пайплайн, роли Coordinator/Sonnet/Opus,
                    # правила ценообразования, lessons learned
    dev.md          # ~80 строк: git conventions, PR workflow, CI rules,
                    # coding standards, test patterns
    ops.md          # ~100 строк: checkpoint protocol, субагент lifecycle,
                    # watchdog rules, context management, философия работы
    tools/
      revit-mcp.md  # ~60 строк: полное описание 18+ инструментов, примеры
      google-ws.md  # ~80 строк: 128 tools breakdown, Sheets/Drive/Gmail patterns
      github.md     # ~40 строк: 26 tools, gh CLI patterns
```

**Правила context файлов:**
- Каждый файл = **self-contained** (не ссылается на другие context файлы)
- Максимум 200 строк (иначе — split)
- Начинается с `## When to read this file:` (помогает агенту решить нужен ли ему этот файл)
- Заканчивается `## Quick Reference:` (таблица или список для copy-paste)

**Пример: context/bim.md (первые 30 строк)**

```markdown
## When to read this file:
Read this when working with Revit models, BIM data, IronPython scripts, 
or any task involving building elements (walls, floors, roofs, etc.)

## IronPython Rules (pyRevit)
- NO f-strings — use .format() or concatenation
- NO `import clr` — already available
- Available globals: doc, uidoc, DB, revit
- Transaction pattern: t.Start("name") → try/except → t.Commit()/t.RollBack()

## BIM Tool Selection
| Task | Tool | Notes |
|------|------|-------|
| Find elements | bim_search | By category, parameter, level |
| List categories | bim_catalog | Returns count per category |
| Inspect element | bim_inspect | By element ID |
| Run custom code | execute_revit_code | IronPython, use as last resort |
| Color elements | colorize_elements | For visual QA |

## Common Patterns
### Get all walls on Level 1
bim_search(category="Walls", parameter="Level", value="Level 1")

### Export BIM data to Excel
bim_export_excel(categories=["Walls","Floors"], output_path="export.xlsx")
```

**3.2 Routing Rules в AGENTS.md**

Slim AGENTS.md будет содержать маршрутизатор (10 строк):

```markdown
## Domain Context (read on demand)
Before starting domain-specific work, read the relevant context file:
- BIM/Revit work → `context/bim.md`
- Tender/pricing work → `context/tender.md`  
- Dev/coding work → `context/dev.md`
- Ops/checkpoint/agent work → `context/ops.md`
- MCP tool details → `context/tools/{server}.md`
Cross-domain tasks: read both files. Cost: 1 tool call per file.
```

**3.3 Domain Declaration Pattern для субагентов**

При spawn субагента, Coordinator добавляет domain header в task:

```
[DOMAIN: tender]
[REQUIRED_SERVERS: google-workspace]
[CONTEXT_FILES: context/tender.md, context/tools/google-ws.md]
[FALLBACK: exec python with gspread library for Sheets operations]

Задача: Разобрать ВОР файл и загрузить позиции в Google Sheets.
```

Субагент при старте:
1. Парсит `[DOMAIN: tender]` → знает свой контекст
2. Читает `[CONTEXT_FILES]` — 1-2 tool calls
3. Проверяет `tools/mode-state.json` → google-workspace active?
4. Если нет → использует `[FALLBACK]` или сообщает Coordinator

**3.4 Автоматическая подсказка домена (sticky mode)**

Агент запоминает текущий рабочий домен в mode-state.json:

```json
{
  "stickyDomain": "tender",
  "stickyConfidence": 0.9,
  "lastDomainMessages": [
    {"text": "Загрузи ВОР в Sheets", "domain": "tender", "ts": "2026-02-24T11:00:00Z"},
    {"text": "Проверь расценки", "domain": "tender", "ts": "2026-02-24T11:05:00Z"}
  ]
}
```

**Правила sticky domain:**
- Если последние 3 сообщения в одном домене → domain "sticky" (confidence 0.9)
- Следующее ambiguous сообщение → используем sticky domain (не переключаем)
- Explicit switch (`/bim`, `/tender`) → сбрасывает sticky
- Кросс-доменный запрос → сбрасывает sticky, читает оба context файла

**3.5 Memory Organization**

Текущий MEMORY.md (383 строки) реорганизуется:

```
MEMORY.md (80 строк)
├── ## Identity & Preferences (кто я, кто Господин, стиль общения)
├── ## Active Projects (текущие проекты с 1-строчным статусом)
├── ## Key Decisions (архитектурные решения с датами)
├── ## Lessons Learned (ТОП-10 самых важных уроков)
└── ## References (ссылки на detail files)

memory/
├── bim_lessons.md      — уроки из Revit/BIM работы
├── tender_lessons.md   — уроки из тендеров
├── dev_lessons.md      — уроки из разработки
└── YYYY-MM-DD.md       — ежедневные логи (как сейчас)
```

**Критерий попадания в MEMORY.md (80 строк):**
- Lesson повторялся 2+ раза → MEMORY.md
- Решение влияет на все домены → MEMORY.md
- Иначе → domain-specific memory file

**Checkpoint 3:**
```bash
python tools/ops.py checkpoint save --project restructuring --label "Phase 3 done: context + domain" \
  --done "context/ directory, routing rules, domain declaration, sticky mode, memory reorg" \
  --next "Phase 4: validation + rollout"
```

**Метрика успеха:**
- Context loading: 0 tool calls (всё injected) → **1-2 tool calls** (on-demand, ~300 строк)
- Субагенты: получают ТОЛЬКО нужный контекст → **экономия ~20K tokens/agent**
- MEMORY.md: 383 → 80 строк injected (-79%)
- Domain routing: explicit, не магический


### Фаза 4: Validation, Rollout & Monitoring (2-3 часа, low risk)

**Цель:** Проверить что реструктуризация не сломала существующие workflows. Постепенный rollout с возможностью отката.

**4.1 Pre-Rollout Validation Checklist**

Перед применением изменений — проверить каждый workflow:

```markdown
## Validation Matrix
| Workflow | Как проверить | Pass Criteria |
|----------|--------------|---------------|
| Heartbeat | Дождаться 2 heartbeats | HEARTBEAT_OK или полезное действие |
| BIM work | Попросить bim_catalog | Возвращает категории |
| Tender spawn | Запустить Sonnet-субагент с tender task | Агент читает context/tender.md, работает |
| Google Sheets | /gws on → sheets read | Данные читаются |
| Memory persistence | Перезапустить сессию | MEMORY.md читается, context понятен |
| Субагент parallel | 2 субагента одновременно (BIM + DEV) | Оба работают, tools не конфликтуют |
| MCP degraded mode | Остановить revit-mcp → heartbeat | Агент видит degraded, предупреждает |
| Rollback | Восстановить из backups/pre-restructuring | Всё как было |
```

**4.2 Rollout Strategy: Feature Flags**

Не всё сразу. Последовательный rollout с проверкой каждого шага:

```
Неделя 1 (Гигиена — Phase 0):
  День 1: Чистка HEARTBEAT.md ✓ → проверка 2 heartbeats
  День 2: Trim MEMORY.md → проверка session start
  День 3: Удаление мусорных файлов → git status clean

Неделя 2 (Slim Files — Phase 1):
  День 1: Slim AGENTS.md + создать context/ops.md → проверка субагент spawn
  День 2: Slim TOOLS.md + создать context/tools/ → проверка MCP tools работают
  День 3: Buffer day — исправление проблем

Неделя 3 (MCP Switch — Phase 2):
  День 1: Создать mode-state.json + health_check.py → проверка healthStatus
  День 2: Tool description tags [REVIT]/[GOOGLE] → проверка tool selection accuracy
  День 3: gws-toggle.ps1 → проверка /gws on + /gws off
  День 4: Buffer day

Неделя 4 (Context — Phase 3):
  День 1: context/bim.md + context/tender.md → проверка routing
  День 2: context/dev.md + context/ops.md → проверка субагент domain declaration
  День 3: Sticky domain + memory reorg → проверка session flow
  День 4: Full integration test (все workflows)
```

**Правило:** Если любой шаг ломает workflow → СТОП, откат этого шага, диагностика, исправление.

**4.3 Rollback Plan**

```bash
# Перед началом Phase 0:
mkdir -p backups/pre-restructuring
cp AGENTS.md TOOLS.md HEARTBEAT.md MEMORY.md backups/pre-restructuring/
git add backups/ && git commit -m "chore: pre-restructuring backup"
```

Откат любого файла:
```bash
cp backups/pre-restructuring/AGENTS.md ./AGENTS.md
```

Откат ВСЕГО:
```bash
cp backups/pre-restructuring/* ./
rm -rf context/
# mcporter.json остался без изменений (always-on config не трогали до Phase 2)
```

**4.4 Monitoring Dashboard**

После rollout — мониторинг через mode-state.json + ops.py:

```bash
# Ежедневная проверка (в heartbeat):
python tools/health_check.py          # MCP servers status
cat tools/mode-state.json             # Current mode + health
python tools/ops.py status --compact  # Checkpoints + agents + crons

# Метрики для сравнения (до/после):
# 1. Injected tokens per prompt (считать из system files size)
# 2. Tool call error rate (ошибочные вызовы неправильных tools)
# 3. Субагент crash rate (падения из-за tool недоступности)
# 4. Switch time (время переключения google-workspace)
# 5. Heartbeat cost (tokens per heartbeat cycle)
```

**4.5 Success Metrics (через 2 недели после rollout)**

| Метрика | До | Цель | Как измерить |
|---------|-----|------|-------------|
| Injected lines | 1446 | ~340 | `wc -l AGENTS.md TOOLS.md HEARTBEAT.md MEMORY.md` |
| Injected tokens | ~35K | ~10K | Estimated from line count |
| Tool confusion | ~5-10% calls | <2% | Manual review of tool call logs |
| Switch time | 5-12 сек | 3-5 сек | Timestamp diff in mode-state.json |
| Субагент crash (MCP) | ~2/week | 0/week | ops.py agent history |
| Heartbeat token cost | ~35K/cycle | ~12K/cycle | Token count per heartbeat |
| Parallel субагенты | Impossible | Working | Run 2 agents in different domains |

**4.6 Continuous Improvement Protocol**

После успешного rollout — ежемесячная гигиена:

1. **Первый понедельник месяца:** Ревью mode-state.json → есть ли degraded серверы? Чистка.
2. **Ревью MEMORY.md:** Удалить outdated entries, перенести в domain memory files.
3. **Ревью context/ files:** Актуальны ли? Обновить tool lists если MCP серверы изменились.
4. **Ревью HEARTBEAT.md:** Удалить ✅ задачи. Добавить новые.
5. **Tool description check:** Новые MCP серверы получили domain tags?

**Checkpoint 4:**
```bash
python tools/ops.py checkpoint save --project restructuring --label "Phase 4 done: validated + rollout plan" \
  --done "Validation matrix, rollout schedule (4 weeks), rollback plan, monitoring dashboard, success metrics" \
  --next "Execute Phase 0 (hygiene cleanup)"
```


---

## ТОП-5 КРИТИЧЕСКИХ ИЗМЕНЕНИЙ К ПЛАНУ

> **Резюме:** Что фундаментально изменилось после Opus-анализа. Это не "улучшения" — это **исправления архитектурных ошибок**, без которых план был бы опасен.

---

### 1. MCP SWITCHING: 4 домена → Бинарный переключатель

**Было:** 4 домена (OPS, BIM, TENDER, DEV) с перезапуском mcporter при каждом переключении. 8 возможных комбинаций. mode.ps1 с hardcoded логикой.

**Стало:** Always-On Slim (5 серверов, ~69 tools постоянно) + единственный бинарный переключатель для google-workspace (on/off).

**Почему критично:**
- Оригинальный plan ломал ВСЕ субагенты при переключении домена (MCP глобальный)
- 4 домена × комбинации = комбинаторный взрыв, не масштабируется
- Параллельные субагенты в разных доменах были **невозможны**
- Теперь: BIM + DEV + OPS работают одновременно, switch только для 128-tool google-workspace

**Impact:** Из "архитектурно сломано" → "работает надёжно".

---

### 2. TOOL CONFUSION: Не удалять tools → Улучшить описания

**Было:** Проблема tool confusion решалась через удаление tools из видимости (domain switching).

**Стало:** Domain tags `[REVIT]`, `[GOOGLE]`, `[GITHUB]` в описании каждого tool. Модель сама фильтрует.

**Почему критично:**
- Удаление tools ≠ решение confusion. Модель путается из-за **похожих описаний**, а не количества.
- 69 tools с хорошими описаниями < 30 tools с плохими описаниями (по accuracy)
- Domain tags — zero cost, zero risk, immediate effect
- Можно применить СЕГОДНЯ за 30 минут, без ожидания полной реструктуризации

**Impact:** Из "сложная инфраструктура для фильтрации" → "30 минут правок в описаниях".

---

### 3. GRACEFUL DEGRADATION: Из "happy path only" → Tier 1/2/3

**Было:** План предполагал что MCP servers всегда работают. Нет health-check, нет retry, нет fallback. Если mcporter не запустился — молчаливый fail.

**Стало:** 
- `mode-state.json` с `healthStatus` для каждого сервера
- `health_check.py` с пингом серверов и обновлением статуса
- Три уровня: Full Mode → Degraded (предупреждение + работа с доступным) → OPS Only (built-in tools)
- Heartbeat watchdog пингует серверы каждые 30 минут

**Почему критично:**
- Revit может быть закрыт → revit-mcp падает → субагенты молча fail
- Google OAuth может expired → google-workspace молча fail  
- Без health-check агент не знает почему tool call вернул ошибку
- С degradation: агент ЗНАЕТ что сервер упал, предупреждает, использует fallback

**Impact:** Из "ломается молча" → "ломается громко + продолжает работать".

---

### 4. СУБАГЕНТЫ: Domain Declaration вместо implicit routing

**Было:** "Coordinator явно вставляет domain context в task" — но субагенты УЖЕ получают injected files с инструкциями. Дублирование + субагенты не знают какие tools доступны.

**Стало:**
- `[DOMAIN: tender]` header в каждом субагент task
- `[REQUIRED_SERVERS: google-workspace]` — явные зависимости
- `[FALLBACK: ...]` — что делать если сервер недоступен
- Субагент сам проверяет `mode-state.json` и принимает решение
- AGENTS.md содержит routing rules → субагент сам читает нужный context файл

**Почему критично:**
- Оригинальный план создавал **implicit coupling** между Coordinator и субагентами
- Coordinator должен был знать КАКОЙ context нужен КАЖДОМУ субагенту
- Теперь: субагент **сам** определяет свой домен из task header → читает нужный context
- Coordinator не усложняется с ростом доменов

**Impact:** Из "Coordinator = бутылочное горлышко" → "субагенты самодостаточны".

---

### 5. ROLLOUT: Из "один большой switch" → 4 недели incremental

**Было:** Подразумевался одномоментный переход: создать все файлы, перенастроить MCP, обновить все скрипты.

**Стало:**
- 4 недели, по 1 фазе в неделю
- Каждый день — 1 атомарное изменение + проверка workflow
- Backup перед каждой фазой → rollback за 30 секунд
- Validation matrix: 8 workflows × pass/fail для каждого шага
- Feature flags: если шаг ломает workflow → СТОП, откат, диагностика

**Почему критично:**
- Реструктуризация workspace агента — это **изменение runtime environment**
- Одна ошибка в AGENTS.md = агент не может работать = полный downtime
- Инкрементальный rollout: максимальный downtime = 1 файл, откат за секунды
- Мониторинг metrics (injected tokens, tool confusion rate) подтверждает что каждый шаг помог

**Impact:** Из "рискованная миграция" → "контролируемая эволюция".

---

### Итого: что анализ спас

| Аспект | Оригинальный план | После анализа |
|--------|-------------------|---------------|
| MCP architecture | 4 домена, перезапуск | Always-On + binary switch |
| Параллельные субагенты | Невозможны | Работают |
| Tool confusion | Domain filtering (complex) | Description tags (simple) |
| Failure handling | Happy path only | Tier 1/2/3 degradation |
| Субагент routing | Implicit, Coordinator-dependent | Explicit, self-routing |
| Rollout risk | Big bang | 4-week incremental |
| Комбинаторика | 8 mode combinations | 2 states (gws on/off) |
| Масштабирование | Не масштабируется | domain-registry.json → N доменов |

**Общий вердикт:** Исходный план имел **правильное направление** (slim files, domain context, mode switching) но **архитектурно опасную реализацию**. Главная ошибка — попытка решить проблему tool confusion через MCP domain switching, не учитывая что MCP глобальный и перезапуск убивает субагентов.

Улучшенный план сохраняет ВСЕ преимущества (slim files -76%, domain context, explicit modes) но убирает главный риск (MCP restart) и добавляет reliability (health checks, degradation, incremental rollout).

---

*Конец анализа. Opus 4.6 out.*
