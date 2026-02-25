---
name: notebooklm
description: Запросы к Google NotebookLM для получения ответов из документов. Используй когда пользователь просит найти информацию в ноутбуках, документации, или упоминает NotebookLM.
---

# NotebookLM Skill для Clawdbot

Интеграция с Google NotebookLM для запросов к документам через Gemini.

## Когда использовать

Триггеры:
- "спроси в ноутбуке", "найди в документах", "notebooklm"
- "что говорит документация", "по нормативке"
- Упоминание конкретного блокнота (ЖК Муза, Сокольники, и т.д.)
- Начало работы над тендером — собрать контекст

## Быстрые команды

### Список блокнотов
```bash
$env:PYTHONIOENCODING="utf-8"; & "C:\Users\kuklev.d.s\clawd\skills\notebooklm\.venv\Scripts\python.exe" "C:\Users\kuklev.d.s\clawd\skills\notebooklm\scripts\notebook_manager.py" list
```

### Задать вопрос
```bash
$env:PYTHONIOENCODING="utf-8"; & "C:\Users\kuklev.d.s\clawd\skills\notebooklm\.venv\Scripts\python.exe" "C:\Users\kuklev.d.s\clawd\skills\notebooklm\scripts\ask_question.py" --question "ВОПРОС" --notebook-id NOTEBOOK_ID
```

### Проверить авторизацию
```bash
$env:PYTHONIOENCODING="utf-8"; & "C:\Users\kuklev.d.s\clawd\skills\notebooklm\.venv\Scripts\python.exe" "C:\Users\kuklev.d.s\clawd\skills\notebooklm\scripts\auth_manager.py" status
```

## Доступные блокноты

| ID | Название | Тема |
|----|----------|------|
| nb-001 | 305. Поликлиника (ASTERUS) | Тендер |
| nb-002 | 295. ЖК MYPRIORITY Dubrovka | Тендер |
| nb-003 | 298. ЖК Сокольники (АЙСОРС) | Тендер |
| nb-004 | 306. ЖК Муза (Мангазея) | Тендер |
| nb-005 | RLM Agent: AI Analytics | Проект |
| nb-006 | Project Panopticon | Проект |
| nb-007 | OpenClaw Bot and n8n | Проект |
| nb-008 | 306. ЖК Муза 2 | Тендер |
| nb-009 | Guarantee Form | Документ |
| nb-010 | 308. Дом Дау | Тендер |
| nb-011 | 299. Квартал на воде | Тендер |
| nb-012 | 302. Гостиница Тверская | Тендер |
| nb-013 | 304. Sezar Tower | Тендер |

## Workflow для тендеров

### При старте нового тендера:
1. Найти соответствующий блокнот (или создать)
2. Задать вопросы для формирования контекста:
   - "Какие требования к монолитным работам?"
   - "Какие нормы расхода материалов указаны?"
   - "Есть ли особые условия по ценообразованию?"
3. Сохранить ответы в `notebooks/{tender_id}/context.md`
4. Передать контекст агенту раздела

### Формат контекста:
```
notebooks/
├── 305-poliklinika/
│   ├── context.md      # Ответы от NotebookLM
│   ├── rules.md        # Правила раздела
│   └── norms.md        # Нормы расхода
├── 298-sokolniki/
│   └── ...
```

## Ограничения

- 50 запросов/день на бесплатном Google аккаунте
- Каждый запрос = новая сессия браузера (~5-10 сек)
- Ответы только из загруженных документов (без галлюцинаций)

## Follow-up вопросы

После каждого ответа NotebookLM спрашивает "Is that ALL you need?".
Если информация неполная — задать уточняющий вопрос с контекстом.
