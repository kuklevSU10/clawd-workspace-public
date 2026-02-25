# Шаблон: Data Analysis Sub-Agent

## Когда использовать
- Анализ таблиц > 50 строк
- Агрегации, группировки, статистика
- Сравнение нескольких источников данных

## Параметры spawn

```
sessions_spawn(
  task: "...",
  model: "claude",           # sonnet + ultrathink для анализа
  # model: "opus",           # opus + ultrathink для сложных паттернов
  thinking: "high",          # ultrathink ВСЕГДА
  runTimeoutSeconds: 3000,   # 50 минут — ultrathink требует времени
  cleanup: "keep"            # сохранить для дебага
)
```

## Шаблон task

```
ЗАДАЧА: [конкретная цель]

ДАННЫЕ:
- Источник: [путь к файлу / Google Sheets ID + range]
- Формат: [Excel/CSV/SQLite]
- Ожидаемый размер: ~[N] строк

ИНСТРУКЦИИ:
1. Использовать tools/excel-to-sqlite для больших файлов
2. SQL запросы вместо полной загрузки
3. Результаты писать в: [путь к output файлу]

ЧЕКПОИНТЫ:
- После загрузки: echo '{"step":"loaded","rows":N}' > checkpoint.json
- После анализа: echo '{"step":"analyzed"}' > checkpoint.json

OUTPUT:
- Краткое резюме (< 500 слов)
- Детали в файл: [path]
- Не возвращать сырые данные в ответ
```

## Пример

```
sessions_spawn(
  task: """
  ЗАДАЧА: Найти дубликаты в ВОР по коду работ

  ДАННЫЕ:
  - Источник: data/vor_combined.db
  - Таблица: vor_items
  
  ИНСТРУКЦИИ:
  1. SELECT code, COUNT(*) FROM vor_items GROUP BY code HAVING COUNT(*) > 1
  2. Для каждого дубликата найти расхождения в ценах
  3. Результаты в projects/vor-analysis/duplicates.md
  
  OUTPUT: Резюме + путь к файлу
  """,
  model: "claude",
  thinking: "high",
  runTimeoutSeconds: 3000
)
```
