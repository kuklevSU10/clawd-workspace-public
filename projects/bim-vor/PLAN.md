# BIM-VOR AUTO-FILL — ГИБКИЙ ПЛАН

## Цель
Автоматически заполнить колонку "Количество ГП" в ВОР заказчика (Excel)
объёмами из открытой BIM модели (Revit), и сделать найденные элементы
полупрозрачными в 3D виде Revit.

## Входные данные
- Excel ВОР: `C:\Users\kuklev.d.s\Downloads\тест\2025-12-16 _Разбивка стоимости работ (корр.5) _этап 1 (ПОС, коробка, кладка).xlsx`
- Revit модель: открыта, MCP на порту 48884

## Ключевые правила
- Писать объём в ОРИГИНАЛЬНЫЙ Excel, не копию
- Если раздел не найден в BIM — всё равно попытаться искать каждую позицию
- Пропускать позицию только после реальной попытки поиска (не сразу)
- 10 попыток retry на каждый агент перед пропуском
- Coordinator НИКОГДА не делает тяжёлую работу сам — только оркестрирует
- Coordinator НИКОГДА не падает — всё тяжёлое идёт в субагенты

## Архитектура инструментов
- **Coordinator (я)**: MCP tools (bim_catalog, bim_search, bim_volumes) — предзагрузка каталога
- **Субагенты**: exec + HTTP POST → http://localhost:48884/revit_mcp/execute_code/
- **Excel**: openpyxl в субагентах (читать/писать через Python скрипты)
- **Полупрозрачность**: IronPython OverrideGraphicSettings через execute_revit_code

## Выбор модели по задаче
| Задача | Агент | Почему |
|--------|-------|--------|
| Парсинг Excel структуры | Sonnet | Механическая задача |
| Семантический матчинг позиций | Opus | Нужен глубокий reasoning |
| HTTP запросы к Revit + запись в Excel | Sonnet | Исполнение, не рассуждение |
| Анализ падений агентов | Opus | Нужен анализ |
| Секция с простыми позициями (<10, чёткие имена) | Sonnet | Экономия |
| Секция с трудными позициями (спец. конструкции) | Opus | Точность важнее |

Все агенты спавнятся с `thinking: "high"` (ultrathink).

---

## ФАЗЫ

### ФАЗА 0: Разведка (Coordinator сам, ≤7 tool calls)
- [ ] 0.1 Читать первые 150 строк Excel — понять структуру (заголовки, разделы, колонка ГП)
- [ ] 0.2 Проверить Revit через MCP — bim_catalog (список типов)
- [ ] 0.3 Сохранить vor_meta.json и bim_cache/catalog.json
- [ ] 0.4 Checkpoint

### ФАЗА 1: Парсинг ВОР (Sonnet субагент, ultrathink)
- [ ] 1.1 Агент читает ВЕСЬ Excel
- [ ] 1.2 Определяет разделы (по структуре строк / нумерации)
- [ ] 1.3 Сохраняет vor_sections/section_XX.json для каждого раздела
- [ ] 1.4 Сохраняет vor_meta.json (индекс колонки ГП, строки разделов)
- [ ] 1.5 Сохраняет vor_sections/section_index.json (список всех разделов)

Формат section_XX.json:
```json
{
  "section_id": "01",
  "section_name": "Кладка стен",
  "header_row": 15,
  "rows": [
    {
      "row_index": 16,
      "num": "1.1",
      "name": "Кладка наружных стен из кирпича КСО 250мм",
      "unit": "м2",
      "qty_gp_col": 7,
      "current_value": null
    }
  ]
}
```

### ФАЗА 2: BIM предзагрузка (Coordinator через MCP)
- [ ] 2.1 bim_catalog → bim_cache/catalog.json (все типы + категории)
- [ ] 2.2 list_levels → bim_cache/levels.json
- [ ] 2.3 Checkpoint

### ФАЗА 3: ЦИКЛ ПО РАЗДЕЛАМ

Для каждого раздела из section_index.json:

```
ИТЕРАЦИЯ РАЗДЕЛА N:
│
├── Coordinator: читает section_XX.json (кратко)
├── Coordinator: выбирает модель (Opus/Sonnet по критериям выше)
├── Coordinator: спавнит Section Expert
│
│   Section Expert (ultrathink):
│   ├── Читает section_XX.json
│   ├── Читает bim_cache/catalog.json
│   ├── Для каждой позиции:
│   │   ├── ШАГИ ПОИСКА:
│   │   │   1. AI reasoning: какие Revit категории/типы подходят к этой позиции
│   │   │   2. HTTP POST execute_revit_code → FilteredElementCollector по категориям
│   │   │   3. Фильтр по ключевым словам из наименования позиции
│   │   │   4. Если нашёл → считаем объём в нужных ед. изм.
│   │   │   5. Если не нашёл → пробуем смежные категории (не сдаёмся после первого)
│   │   │   6. Если после 3 попыток ничего → записываем "НЕ НАЙДЕНО" в results JSON
│   │   │
│   │   ├── Нашёл объём → openpyxl: пишем в col ГП оригинального Excel
│   │   ├── Нашёл элементы → HTTP colorize_elements: полупрозрачность в 3D
│   │   └── Сохраняем промежуточный прогресс в results/section_XX_progress.json
│   │
│   └── Готово → сохраняет results/section_XX_done.json → DONE
│
├── Coordinator: проверяет results/section_XX_done.json
├── Coordinator: обновляет PROGRESS.md [x]
└── Coordinator: переходит к следующему разделу
```

**Retry логика (10 попыток):**
```
Попытка 1-3: стандартная стратегия
Попытка 4-6: расширенный поиск (больше категорий, fuzzy matching)
Попытка 7-9: HTTP запрос с более общим запросом
Попытка 10:  Opus анализ почему не нашли → финальная попытка
После 10:    Пропустить, записать в лог с подробным объяснением
```

**Анализ падений:**
- Coordinator читает logs/section_XX_agentN.log
- Определяет причину: timeout / JSON parse error / Revit connection / логика
- Исправляет промпт для следующей попытки
- Если Sonnet падает 3+ раз → переключаем на Opus

### ФАЗА 4: Финал
- [ ] 4.1 Отчёт: сколько позиций заполнено / пропущено / ошибок по разделам
- [ ] 4.2 Сохранить отчёт в results/FINAL_REPORT.md
- [ ] 4.3 Зафиксировать всё как skills/bim-vor/SKILL.md
- [ ] 4.4 Checkpoint финальный

---

## Файлы проекта
```
projects/bim-vor/
├── PLAN.md               ← этот файл
├── PROGRESS.md           ← трекер разделов
├── vor_meta.json         ← структура Excel (колонки, строки)
├── vor_sections/
│   ├── section_index.json
│   ├── section_01.json
│   └── section_NN.json
├── bim_cache/
│   ├── catalog.json      ← все типы Revit
│   └── levels.json
├── results/
│   ├── section_01_done.json
│   └── FINAL_REPORT.md
├── logs/
│   ├── section_01_attempt1.log
│   └── ...
└── agent_prompts/
    ├── parser_prompt.md
    └── section_expert_prompt.md
```

## Технические детали

### HTTP запрос к Revit из субагента
```python
import urllib.request, json
payload = json.dumps({"code": "..."}).encode()
req = urllib.request.Request(
    "http://localhost:48884/revit_mcp/execute_code/",
    data=payload, headers={"Content-Type": "application/json"}, method="POST"
)
with urllib.request.urlopen(req, timeout=30) as resp:
    result = json.loads(resp.read())
```

### Полупрозрачность элементов в Revit
```python
# IronPython код для execute_revit_code
ogs = DB.OverrideGraphicSettings()
ogs.SetSurfaceTransparency(70)  # 70% прозрачности
t = DB.Transaction(doc, "BIM-VOR transparency")
t.Start()
for eid in element_ids:
    view.SetElementOverrides(DB.ElementId(eid), ogs)
t.Commit()
```

### openpyxl запись в Excel
```python
from openpyxl import load_workbook
wb = load_workbook(r"C:\Users\...\тест\2025-12-16 ....xlsx")
ws = wb.active
ws.cell(row=row_idx, column=qty_col).value = volume
wb.save(r"C:\Users\...\тест\2025-12-16 ....xlsx")  # оригинал
```

---

## Уроки (обновляется по ходу)
- Субагенты НЕ имеют MCP — только exec + Read/Write/Edit
- HTTP POST на localhost:48884 работает из exec (urllib, не requests)
- Coordinator предзагружает BIM каталог через MCP и сохраняет в файл
