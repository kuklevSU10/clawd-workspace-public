# Excel/Google Sheets → SQLite Toolkit

Автономная система для работы с большими таблицами через SQL.

## Установка

```bash
cd tools/excel-to-sqlite
pip install -r requirements.txt
```

## Использование

### 1. Импорт Excel → SQLite

```bash
# Локальный файл
python import.py --file "path/to/vor.xlsx" --db "vor.db"

# Google Sheets
python import.py --gsheet "1FkMGiiF_ekfkx-AFxe3oZF4pzGYVlYHfKH1cgWnr4hE" --db "vor.db"

# Тестовый импорт (первые 100 строк)
python import.py --file "vor.xlsx" --db "test.db" --max-rows 100
```

**Результат:**
- `vor.db` — SQLite база со всеми листами
- `vor.meta.json` — метаданные (структура, типы колонок)

### 2. Запросы к базе

```bash
# Список таблиц
python query.py --db "vor.db" --tables

# Схема базы
python query.py --db "vor.db" --schema

# SQL запрос
python query.py --db "vor.db" --sql "SELECT * FROM Расчет LIMIT 10"

# Экспорт в JSON
python query.py --db "vor.db" --sql "SELECT category, COUNT(*) as count FROM materials GROUP BY category" --format json
```

## Преимущества

✅ **Малый контекст:** загружаю только нужные строки  
✅ **Структурированный анализ:** SQL агрегации без загрузки данных  
✅ **Автономность:** не зависит от Google Sheets API  
✅ **Точечная работа:** гипотеза → запрос → проверка

## Workflow для ВОР анализа

1. **Экспорт:**
   ```bash
   python import.py --gsheet "1FkMGiiF_ekfkx-AFxe3oZF4pzGYVlYHfKH1cgWnr4hE" --db "vor1.db"
   ```

2. **Изучение структуры:**
   ```bash
   python query.py --db "vor1.db" --schema > schema.json
   python query.py --db "vor1.db" --tables
   ```

3. **Анализ примеров:**
   ```sql
   -- Первые 10 строк
   SELECT * FROM Расчет LIMIT 10
   
   -- Уникальные категории
   SELECT DISTINCT category FROM Материалы
   
   -- Агрегация
   SELECT type, COUNT(*), AVG(price) FROM Работы GROUP BY type
   ```

4. **Генерация выводов:**
   - Паттерны наименований
   - Структура расценок
   - Формулы накруток

## Обратная выгрузка

```python
# Python скрипт для экспорта SQL → Excel
import pandas as pd
import sqlite3

conn = sqlite3.connect('vor_generated.db')
df = pd.read_sql_query("SELECT * FROM Расчет", conn)
df.to_excel('vor_generated.xlsx', index=False)
```

Или через Google Sheets API (через MCP google-workspace).
