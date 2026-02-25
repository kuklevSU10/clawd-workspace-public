---
name: tender-department
description: Управление тендерным отделом через ИИ-агентов. Создание тендеров, анализ требований, расчёт стоимости, мониторинг дедлайнов. Агенты полностью автономны и работают на Claude Opus 4.
homepage: https://github.com/parcadei/Continuous-Claude
user-invocable: true
metadata: {"clawdbot":{"emoji":"📋","requires":{"bins":["curl","uv","python"],"env":[],"config":[]},"note":"Требует запущенного FastAPI сервера на порту 8100 и прокси на порту 8082. Директория проекта: E:/Continuous-Claude/opc"}}
---

# Тендерный отдел — ИИ-Агенты

Система трёх автономных ИИ-агентов на базе Claude Opus 4.6 для автоматизации тендерного отдела:

- **Менеджер тендеров** (`tender-manager`) — создание тендеров, координация, мониторинг
- **Аналитик требований** (`requirements-analyst`) — разбор документов, извлечение требований
- **Специалист по ценообразованию** (`pricing-specialist`) — расчёт стоимости, КП

## Запуск системы

Перед использованием убедись, что сервисы запущены. Если нет — запусти:

```bash
# Терминал 1: Прокси для Claude (использует подписку Claude Code)
cd E:/Continuous-Claude/opc
uv run python scripts/tender/claude_proxy.py
# Будет доступен на http://localhost:8082

# Терминал 2: FastAPI сервер тендерного отдела
cd E:/Continuous-Claude/opc
uv run python scripts/tender/server.py
# Будет доступен на http://localhost:8100
```

Проверка готовности:
```bash
curl -s http://localhost:8100/health | python -m json.tool
curl -s http://localhost:8082/health | python -m json.tool
```

## Создание тендера

```bash
curl -s -X POST http://localhost:8100/tenders \
  -H "Content-Type: application/json" \
  -d '{
    "tender_number": "2026-001",
    "title": "Поставка серверного оборудования",
    "description": "Поставка и монтаж серверного оборудования для ЦОД",
    "deadline": "2026-03-15T18:00:00+03:00",
    "budget_limit": 5000000.00,
    "status": "new"
  }' | python -m json.tool
```

## Список тендеров

```bash
# Все тендеры
curl -s http://localhost:8100/tenders | python -m json.tool

# Только активные
curl -s "http://localhost:8100/tenders?status=analyzing" | python -m json.tool

# По статусам: new, analyzing, pricing, approved, submitted, won, lost, cancelled
```

## Статус конкретного тендера

```bash
# Заменить {id} на числовой ID тендера
curl -s http://localhost:8100/tenders/{id} | python -m json.tool
```

## Дедлайны

```bash
# Тендеры с дедлайном в ближайшие 7 дней
curl -s "http://localhost:8100/deadlines?days=7" | python -m json.tool

# Срочные (3 дня)
curl -s "http://localhost:8100/deadlines?days=3" | python -m json.tool
```

## Запуск агентов

### Запустить конкретного агента

```bash
# Менеджер тендеров
curl -s -X POST http://localhost:8100/agents/tender-manager/run \
  -H "Content-Type: application/json" \
  -d '{"max_tasks": 10}' | python -m json.tool

# Аналитик требований
curl -s -X POST http://localhost:8100/agents/requirements-analyst/run \
  -H "Content-Type: application/json" \
  -d '{"max_tasks": 10}' | python -m json.tool

# Специалист по ценообразованию
curl -s -X POST http://localhost:8100/agents/pricing-specialist/run \
  -H "Content-Type: application/json" \
  -d '{"max_tasks": 10}' | python -m json.tool
```

### Запустить всех агентов сразу

```bash
curl -s -X POST http://localhost:8100/agents/run-all \
  -H "Content-Type: application/json" \
  -d '{"max_tasks": 20}' | python -m json.tool
```

## Создание задач для агентов вручную

```bash
# Назначить анализ требований
curl -s -X POST http://localhost:8100/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "tender_id": 1,
    "task_type": "analyze_requirements",
    "assigned_to": "requirements-analyst",
    "input_data": {"documents": []}
  }' | python -m json.tool

# Запросить расчёт стоимости
curl -s -X POST http://localhost:8100/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "tender_id": 1,
    "task_type": "calculate_pricing",
    "assigned_to": "pricing-specialist",
    "input_data": {}
  }' | python -m json.tool
```

## Аудит действий агентов

```bash
# История действий по тендеру (заменить {id} на ID)
curl -s http://localhost:8100/audit/{id} | python -m json.tool
```

## Проверка статуса задачи

```bash
# Статус конкретной задачи (заменить {id} на ID задачи)
curl -s http://localhost:8100/tasks/{id} | python -m json.tool
```

## Типичный рабочий процесс

1. **Создать тендер** → `POST /tenders`
2. **Добавить задачу для аналитика** → `POST /tasks` с `task_type: "analyze_requirements"`
3. **Запустить агентов** → `POST /agents/run-all`
4. **Проверить результат** → `GET /tenders/{id}` и `GET /audit/{id}`
5. **Если анализ завершён** → автоматически создаётся задача для специалиста по ценообразованию
6. **Финальное КП** → менеджер утверждает через задачу `approve_pricing`

## Файлы системы

```
E:/Continuous-Claude/opc/scripts/tender/
├── agents/
│   ├── base_agent.py           # Базовый класс агентов
│   ├── tender_manager.py       # Менеджер тендеров
│   ├── requirements_analyst.py # Аналитик требований
│   └── pricing_specialist.py   # Специалист по ценообразованию
├── database/
│   ├── models.py               # Pydantic модели
│   ├── tender_db.py            # CRUD операции с PostgreSQL
│   └── migrations/
│       └── 001_create_tender_tables.sql
├── claude_proxy.py             # Прокси для Claude CLI (порт 8082)
└── server.py                   # FastAPI REST API (порт 8100)
```

## Конфигурация

Переменные окружения в `E:/Continuous-Claude/opc/.env`:

```bash
DATABASE_URL=postgresql://claude:claude_dev@localhost:5432/continuous_claude
ANTHROPIC_BASE_URL=http://localhost:8082  # Прокси через Claude Code подписку
TENDER_PORT=8100
CLAUDE_PROXY_PORT=8082
```

## Репозиторий

Исходный код: https://github.com/parcadei/Continuous-Claude (папка `opc/scripts/tender/`)
