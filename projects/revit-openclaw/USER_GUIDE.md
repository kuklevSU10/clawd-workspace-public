# Руководство пользователя: Revit + OpenClaw

> Для Господина. Всё через Telegram. Revit должен быть запущен.

---

## Запуск системы (5 шагов)

```
1. Открыть Revit → открыть .rvt файл проекта
2. Дождаться загрузки pyRevit (вкладка на ленте)
3. В Telegram написать: "Revit работает?"
   → Ответ: "active | healthy | ФХ_ADMK..."
4. Готово. Система активна.
```

---

## Что можно спрашивать

### Статус и информация о модели

| Вопрос | Что получишь |
|--------|-------------|
| "Revit работает?" | Статус подключения + имя модели |
| "Какие уровни в модели?" | Список уровней с отметками |
| "Сколько элементов в модели?" | Статистика по категориям |
| "Информация о проекте" | Номер проекта, адрес, клиент |

### Просмотр видов

| Вопрос | Что получишь |
|--------|-------------|
| "Покажи 3D вид" | PNG изображение {3D} |
| "Покажи план 1 этажа" | PNG изображение (поддерживает кириллицу) |
| "Список всех видов" | Полный список видов модели |
| "Текущий вид" | Имя и тип активного вида |

### Поиск и анализ элементов

| Вопрос / Команда | Что получишь |
|--------|-------------|
| `bim_query("стены на 2 этаже")` | Список стен с параметрами |
| `bim_query("кладочные стены")` | Только кирпич/блоки |
| `bim_query("перекрытия из монолита")` | Монолитные перекрытия |
| `bim_query("трубы диаметром 50мм")` | Трубы DN50 |
| `bim_catalog()` | Каталог всех типов элементов |
| `bim_search(keywords=["кирпич"])` | Семантический поиск |

### Объёмы и тендерные данные

| Команда | Что получишь |
|---------|-------------|
| `bim_volumes()` | Объёмы по всем категориям |
| `bim_volumes(group_by="level")` | Объёмы по уровням |
| `bim_volumes(group_by="type")` | Объёмы по типам |
| `bim_summary()` | Сводка: архитектура / конструктив / ОВиК |
| `bim_to_vor()` | ВОР из BIM (JSON) |
| `bim_vor_to_sheets()` | ВОР → Google Sheets (новая таблица) |
| `bim_vor_to_sheets(spreadsheet_id="1abc...")` | ВОР → существующая таблица |

### Верификация ВОР заказчика

| Команда | Что получишь |
|---------|-------------|
| `vor_vs_bim(vor_file="C:/path/vor.xlsx")` | Сравнение Excel ВОР с BIM |
| `vor_vs_bim(vor_data='[{"name":"Кладка","unit":"м3","volume":450}]')` | Проверка конкретных позиций |

**Формат Excel ВОР:** любой стандартный файл с колонками Наименование / Ед.изм / Объём (система автоматически найдёт заголовок).

### Аудит модели

| Команда | Что проверяет |
|---------|-------------|
| `bim_audit()` | Все проверки (5 видов) |
| `bim_audit(checks=["zero_volume"])` | Элементы с нулевым объёмом |
| `bim_audit(checks=["missing_level"])` | Элементы без привязки к уровню |
| `bim_audit(checks=["duplicate_elements"])` | Дубликаты в одном месте |
| `bim_audit(checks=["missing_params"])` | Элементы без марки (Mark) |
| `bim_audit(checks=["unused_families"])` | Загруженные но неиспользуемые семейства |

### Связанные файлы (Linked files)

| Команда | Что получишь |
|---------|-------------|
| `list_linked_files()` | Список всех связанных файлов |
| `bim_catalog_linked(link_name="АР")` | Каталог из связанного файла |

### Визуализация

| Команда | Что делает |
|---------|-----------|
| `color_splash(category_name="Стены", parameter_name="Mark")` | Окраска стен по марке |
| `color_splash(category_name="Перекрытия", parameter_name="Level")` | Окраска перекрытий по уровню |
| `clear_colors(category_name="Стены")` | Снять окраску |

### Документация и поиск API

| Команда | Что получишь |
|---------|-------------|
| `search_docs("FilteredElementCollector")` | Поиск в Revit API docs |
| `retrieve_doc("FilteredElementCollector")` | Полная документация класса |
| `search_encyclopedias("кладка толщина")` | Поиск по нашим энциклопедиям |
| `search_library("how to get wall volume")` | Поиск в Building Coder Blog |

---

## Полный тендерный цикл (шаг за шагом)

```
Шаг 1. Открыть Revit + модель проекта
Шаг 2. "Revit работает?" → убедиться что connected

Шаг 3. bim_summary() → понять состав модели (что распознано)
Шаг 4. bim_volumes(group_by="level") → объёмы по этажам

Шаг 5. bim_to_vor() → сгенерировать ВОР JSON
Шаг 6. bim_vor_to_sheets() → записать в Google Sheets
       → получить ссылку на таблицу

Шаг 7. (Если есть Excel ВОР заказчика):
       vor_vs_bim(vor_file="path/to/vor.xlsx") → сравнение
       → red_flags > 3% = позиции требующие внимания
       → missing_in_vor = что заказчик не учёл

Шаг 8. bim_audit() → проверить модель на ошибки
Шаг 9. bim_report() → финальный отчёт
```

---

## Типичные проблемы

| Проблема | Решение |
|----------|---------|
| "Revit не запущен" | Открыть Revit, открыть .rvt файл |
| "pyRevit Routes не отвечает" | pyRevit → Settings → Routes → Enable → Reload |
| "Нет открытого проекта" | Открыть .rvt файл в Revit |
| "Таймаут" | Модель большая, подождать 60-120 секунд |
| color_splash Стены > 18000 элементов | Займёт ~7 минут, это нормально |
| "Google Sheets не авторизован" | mcporter переавторизовать google-workspace |
| "Building Coder Blog не построен" | Запустить: `python revit-docs-mcp/scripts/prepare_blog.py` |

---

## Параметры bim_summary (что значат группы)

| Группа | Что включает |
|--------|-------------|
| `structural.monolith` | Монолитный железобетон (стены, перекрытия, колонны) |
| `structural.masonry` | Кирпичная и блочная кладка |
| `structural.steel` | Металлоконструкции |
| `architectural.windows` | Окна всех типов |
| `architectural.doors` | Двери всех типов |
| `architectural.stairs` | Лестницы |
| `architectural.roofing` | Кровля (мягкая, металл, и т.д.) |
| `mep.duct` | Воздуховоды ОВ |
| `mep.pipe` | Трубы (водопровод, отопление, ГВС) |
| `mep.equipment` | Оборудование (насосы, вентиляторы) |

**Coverage:** Система распознаёт ~75%+ элементов. Нераспознанные = элементы с нестандартными именами типов.

---

## Полный список MCP tools

### revit-mcp (19 tools)
`get_revit_status`, `get_model_info`, `list_levels`, `list_revit_views`,
`get_current_view_info`, `get_current_view_elements`, `get_revit_view`,
`list_family_categories`, `list_families`, `execute_revit_code`,
`color_splash`, `clear_colors`, `list_category_parameters`,
`bim_catalog`, `bim_inspect`, `bim_search`, `bim_summary`,
`bim_volumes`, `bim_to_vor`, `bim_vor_generate`, `vor_vs_bim`,
`bim_audit`, `bim_report`, `bim_export`, `bim_links`,
`list_linked_files`, `bim_catalog_linked`, `bim_query`

### revit-docs (6 tools)
`search_docs`, `retrieve_doc`, `retrieve_docs`,
`search_encyclopedias`, `search_library`, `search_sdk`
