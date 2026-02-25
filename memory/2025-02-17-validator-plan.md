# План улучшения алгоритма расценки v2
## Дата: 2026-02-17 21:31

## Что сделано сегодня:
1. NotebookLM интегрирован в Clawdbot (skills/notebooklm/)
2. 13 блокнотов доступны
3. Тест на ЖК Сокольники — работает
4. Gemini rematch v2 протестирован (embeddings + Gemini)
5. OpenRouter ключ сохранён в .env

## Структура vor_validator создана:
- tools/vor_validator/
- tools/vor_validator/cache/
- tools/vor_validator/reports/
- tools/vor_validator/logs/

## ПЛАН РЕАЛИЗАЦИИ (следующие шаги):

### 1.1.2 Создать validator_config.py
```python
NOTEBOOKLM_PAUSE_SEC = 45  # пауза между запросами
BATCH_SIZE = 5             # позиций за один запрос
CACHE_TTL_DAYS = 7
```

### 1.1.3 Rate limiter для NotebookLM
### 1.1.4 Логгер

### 1.2 Парсер ВОР заказчика
- 1.2.1 Чтение из Google Sheets
- 1.2.2 Извлечение полей
- 1.2.3 Группировка по разделам
- 1.2.4 Сохранение в JSON

### 1.3 Batch-запросы к NotebookLM
- Формирование вопроса для 5-10 позиций
- Парсинг ответа
- Retry с паузой

### 1.4 Классификация
- 🟢 есть в документации, объёмы ±10%
- 🟡 есть, объёмы >10% отличаются
- 🔴 нет в документации
- 🔵 пропущено заказчиком (дополнить)

### 1.5-1.7 Отчёт и вопросы заказчику

## Ключевые файлы:
- skills/notebooklm/SKILL.md — как использовать NotebookLM
- tools/gemini_rematch_v2.py — embeddings + Gemini матчинг
- .env — OpenRouter ключ

## Команда запроса к NotebookLM:
```powershell
$env:PYTHONIOENCODING="utf-8"
& "C:\Users\kuklev.d.s\clawd\skills\notebooklm\.venv\Scripts\python.exe" `
  "C:\Users\kuklev.d.s\clawd\skills\notebooklm\scripts\ask_question.py" `
  --question "ВОПРОС" --notebook-id NOTEBOOK_ID
```

## Блокноты тендеров:
- nb-001: 305. Поликлиника (ASTERUS)
- nb-002: 295. ЖК MYPRIORITY Dubrovka
- nb-003: 298. ЖК Сокольники
- nb-004: 306. ЖК Муза
- nb-010: 308. Дом Дау
- nb-011: 299. Квартал на воде
- nb-012: 302. Гостиница Тверская
- nb-013: 304. Sezar Tower
