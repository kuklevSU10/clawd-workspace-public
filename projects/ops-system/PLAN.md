# OPS SYSTEM — Единая система чекпоинтов и логов

## Задача
Пересобрать разрозненную систему чекпоинтов под новую крутую архитектуру.
Ничего не стирать — только мигрировать и улучшать.

## Текущее состояние (что есть)

### Два старых менеджера (несовместимые):
1. `tools/checkpoint_manager.py` — новый, хранит в `memory/checkpoints/index.json` + MD файлы
   - 5 реальных чекпоинтов от 18.02
2. `tools/checkpoint-manager.py` — старый, хранит в `projects/<name>/checkpoint.json`
   - 1 реальный чекпоинт: vor-analysis

### Нет вообще:
- Cron run логов
- Agent run логов
- Единой БД

## Целевая архитектура

```
C:\Users\kuklev.d.s\clawd\
└── data\
    └── ops.db (SQLite)          # единая БД операций
        ├── checkpoints           # все чекпоинты всех проектов
        ├── cron_runs             # история запусков cron
        ├── agent_runs            # история субагентов  
        └── work_events           # ключевые события (WORK_LOG.md → БД)

└── tools\
    └── ops.py                    # единый CLI (заменяет оба менеджера)
```

## CLI API (новый ops.py)

```bash
# Чекпоинты
python tools/ops.py checkpoint save --project tender_muza --label "Этап 1 done" --done "..." --next "..."
python tools/ops.py checkpoint list [--project X] [--limit 20]
python tools/ops.py checkpoint status
python tools/ops.py checkpoint recover --id ckpt_20260218_193034

# Cron логи
python tools/ops.py cron start --job "git-autocommit"
python tools/ops.py cron finish --job "git-autocommit" --result "3 files committed"
python tools/ops.py cron fail --job "git-autocommit" --error "push failed"
python tools/ops.py cron history [--job X] [--limit 20]

# Агент логи
python tools/ops.py agent start --name "krovlya-expert" --session "sess-abc123"
python tools/ops.py agent finish --session "sess-abc123" --result "ENCYCLOPEDIA done, 1013 lines"
python tools/ops.py agent fail --session "sess-abc123" --error "context overflow"
python tools/ops.py agent history [--limit 20]

# Общий дашборд
python tools/ops.py status           # всё сразу: последние чекпоинты + активные агенты + cron
python tools/ops.py status --compact  # однострочный вывод для HEARTBEAT
```

## Схема БД (ops.db)

```sql
-- Чекпоинты
CREATE TABLE checkpoints (
    id TEXT PRIMARY KEY,          -- ckpt_20260218_184603
    project TEXT NOT NULL,        -- tender_muza_kladka
    label TEXT NOT NULL,          -- "Этап 1 завершён"
    done TEXT,                    -- что было сделано
    next_step TEXT,               -- следующий шаг
    questions TEXT,               -- открытые вопросы
    files_snapshot TEXT,          -- JSON с файлами проекта
    created_at TEXT NOT NULL      -- ISO timestamp
);

-- Cron запуски
CREATE TABLE cron_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_name TEXT NOT NULL,       -- git-autocommit
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT,                  -- running / success / failed
    result TEXT,                  -- краткий результат
    error TEXT                    -- текст ошибки
);

-- Субагент запуски
CREATE TABLE agent_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_name TEXT NOT NULL,     -- krovlya-expert
    session_key TEXT,             -- agent:main:subagent:uuid
    model TEXT,                   -- claude / opus
    task_summary TEXT,            -- краткое описание задачи
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT,                  -- running / completed / failed / aborted
    result TEXT,                  -- краткий результат
    tokens_used INTEGER,          -- если известно
    error TEXT
);

-- Ключевые события
CREATE TABLE work_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,     -- checkpoint / cron_fail / agent_abort / milestone
    project TEXT,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);
```

## Этапы реализации

### Этап 1: Создать ops.db + схему
- Создать `data/` папку если нет
- Инициализировать SQLite БД
- Создать все 4 таблицы

### Этап 2: Написать ops.py
- argparse CLI со всеми командами
- Читать/писать в ops.db
- Полный вывод с flush=True (для subprocess)
- Без emoji в print()

### Этап 3: Миграция данных
Все данные перенести в ops.db, НЕ удалять исходники до проверки.
1. Из `memory/checkpoints/index.json` (5 записей)
2. Из `projects/vor-analysis/checkpoint.json` (1 запись)
3. (Остальные projects не имеют checkpoint.json — пропустить)

### Этап 4: Обновить документацию
1. `AGENTS.md` — обновить раздел Checkpoints, заменить старую команду на `python tools/ops.py`
2. `HEARTBEAT.md` — добавить `python tools/ops.py status --compact` в периодические задачи
3. `templates/subagent-task-template.md` — если существует, обновить команды
4. `TOOLS.md` — добавить раздел про ops.py

### Этап 5: Проверить что всё работает
```bash
python tools/ops.py status
python tools/ops.py checkpoint list
python tools/ops.py cron history
```

## Что НЕ делать
- НЕ удалять старые checkpoint_manager.py и checkpoint-manager.py (оставить как legacy)
- НЕ стирать memory/checkpoints/ или projects/ папки
- НЕ менять API cron tool в gateway
- НЕ спавнить субагентов — сделать всё самому

## Файлы для изучения перед работой
- `tools/checkpoint_manager.py` — уже прочитан, содержит логику save/list/status/recover
- `tools/checkpoint-manager.py` — уже прочитан, содержит логику init/update/complete
- `memory/checkpoints/index.json` — 5 записей для миграции
- `projects/vor-analysis/checkpoint.json` — 1 запись для миграции
- `AGENTS.md` — раздел "Checkpoints" для обновления
- `HEARTBEAT.md` — периодические задачи для обновления
- `templates/subagent-task-template.md` — если существует

## Финальный отчёт (записать в projects/ops-system/RESULT.md)
- Что создано
- Как мигрированы данные
- Пример вывода ops.py status
- Что обновлено в документации
- Что старое оставлено (legacy)
