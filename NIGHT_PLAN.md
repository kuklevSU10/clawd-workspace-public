# NIGHT_PLAN.md — Ночной автопилот 2026-02-23
# Господин спит. Выполнять строго по порядку. Не торопиться.
# После каждого шага: checkpoint + commit + отметить [x]

---

## ПРИНЦИПЫ НОЧНОЙ РАБОТЫ
- Лучше 10 раз подумать и 1 раз сделать
- Каждый шаг = полноценный результат, не заготовка
- Тесты обязательны — не закрывать шаг без доказательства что работает
- Ревью Opus = обязательно перед переходом к следующему блоку
- Замечания Opus = отрабатывать все P0/P1, не пропускать

---

## БЛОК 1: revit-openclaw финализация

### [x] ШАГ 1.0: tbc-indexer
2081 постов в SQLite + embeddings + search_library + search_all — DONE

### [x] ШАГ 1.1: Opus ревью — DONE. Score: 8.2/10. REVIEW_TBC.md записан.
- Агент: opus-review-tbc (уже запущен, ждём)
- Результат: REVIEW_TBC.md со score + P0 замечания

### [x] ШАГ 1.2: DONE — bim_query AI layer, vor_vs_bim tolerance+semantic, search_sdk dual-backend
- agent-bim-query-ai (93b8216b) — AI слой для bim_query
- agent-vor-tolerance (1545ac23) — tolerance + semantic matching
- agent-search-sdk (01b5311f) — search_sdk через revit-api skill
Когда ВСЕ 3 завершатся → шаг 1.3 E2E тест → 1.4 pyRevit sync → Блок 2 Navisworks
После получения REVIEW_TBC.md:
- Прочитать все P0/P1 замечания
- Для каждого — спавнить агента (Sonnet) с конкретной задачей
- Макс 3 агента параллельно
- Каждый агент: реализовать + тест + commit

### [x] ШАГ 1.3: DONE — E2E 10/10 PASS + search_library PASS + search_sdk PASS
```
python tools/test_e2e_user_scenarios.py
```
Дополнительно:
```python
search_library("получить объём стены")          # → статьи с кодом
search_all("как армировать монолитную плиту")   # → library + encyclopedias
search_library("FilteredElementCollector")      # → топ-5 статей
```
Ожидаем: 10/10 PASS + search_library возвращает релевантные результаты

### [x] ШАГ 1.4: DONE — pyRevit extension synced (19 files)
```powershell
$src = "C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\mcp-server-for-revit-python\revit_mcp"
$dst = "$env:APPDATA\pyRevit\Extensions\revit-mcp-python.extension\revit_mcp"
Copy-Item $src $dst -Recurse -Force
```
Commit обоих репо.

---

## БЛОК 2: Navisworks интеграция

### [x] ШАГ 2.0: DONE — NAVISWORKS_RESEARCH.md (564 строки, commit 1889ad7)
Ключевой вывод: нужен C# плагин (как pyRevit Routes) на порту 48885. pythonnet не работает на Py3.14. NavisworksApplication headless доступен для batch-операций.
Спавнить:
```
label: "navisworks-research"
model: opus
thinking: high
timeout: 3000s
```
Задача: полный анализ Navisworks API + что нужно нам

**Что исследовать:**
1. Navisworks API (COM API, .NET, Python через comtypes/win32com)
2. NWC/NWD форматы — как открывать, парсить через Python
3. Clash Detection API — получить список коллизий программно
4. Quantification (takeoff) — объёмы через Navisworks
5. TimeLiner API — 4D планирование
6. Search Sets — выборки элементов
7. Экспорт: что можно вытащить в JSON/Excel/CSV
8. Revit → NWC → Navisworks pipeline
9. Open-source альтернативы (IfcOpenShell clash detection)
10. Реальная ценность для тендерного отдела СУ-10

**Результат:** NAVISWORKS_RESEARCH.md (300+ строк):
- Топ-5 инструментов которые реально помогут
- Для каждого: описание + API пример + ценность для нас
- Общий план интеграции (фазы)

### [x] ШАГ 2.1: Составление плана интеграции — DONE (NAVISWORKS_PLAN.md, C# архитектура 5 фаз)
После исследования → NAVISWORKS_PLAN.md:

**Структура плана:**
- Фаза 0: Проверка установки + COM подключение (1-2ч)
- Фаза 1: Базовые инструменты (open_nwd, get_elements, get_properties) (3-4ч)
- Фаза 2: Clash Detection (get_clashes, export_clash_report) (3-4ч)
- Фаза 3: Quantification / объёмы (3-4ч)
- Фаза 4: Интеграция с MCP сервером (2-3ч)
- Фаза 5: E2E тест + документация (1-2ч)

**Для каждой фазы:**
- Конкретные файлы которые будут созданы
- Тесты которые докажут что работает
- Возможные блокеры и как их обходить

### [x] ШАГ 2.2: [СЛЕДУЮЩИЙ] Реализация Фаза 0 — COM подключение — DONE (C# plugin + Python MCP tools, 1611 lines, commit cf6e4bda)
Задача агенту (Sonnet):
- Проверить есть ли Navisworks в системе
- Написать `navisworks_mcp/connect.py` — подключение через COM
- Тест: открыть Navisworks, получить версию
- Если нет COM — fallback на NWD парсинг через Python

### [x] ШАГ 2.3: Реализация Фаза 1 — Базовые инструменты — DONE
Агент (Sonnet):
- `navisworks_mcp/tools/nwd_open.py` — открыть модель
- `navisworks_mcp/tools/nwd_elements.py` — список элементов с параметрами
- `navisworks_mcp/tools/nwd_export.py` — экспорт в JSON/Excel
- Тест каждого инструмента на реальном NWD файле

### [x] ШАГ 2.4: Реализация Фаза 2 — Clash Detection — DONE
Агент (Sonnet):
- `navisworks_mcp/tools/clash_detect.py`
- Найти все коллизии между дисциплинами (АР vs КЖ vs ОВ)
- Экспорт: `[{element_id, discipline_a, discipline_b, point_xyz, severity}]`
- Тест: посчитать коллизии в тестовой модели

### [x] ШАГ 2.5: Реализация Фаза 3 — Quantification — DONE
Агент (Sonnet):
- `navisworks_mcp/tools/quantification.py`
- Извлечь объёмы/площади/длины из Navisworks Quantification
- Сопоставить с нашим ВОР через паттерны
- Тест: объёмы должны совпадать с bim_volumes (±5%)

### [x] ШАГ 2.6: Реализация Фаза 4 — MCP интеграция — DONE
Агент (Sonnet):
- Создать `navisworks-mcp/main.py` — FastMCP сервер
- Инструменты: open_nwd, nwd_elements, get_clashes, nwd_quantification, nwd_report
- Зарегистрировать в mcporter.json
- Тест: вызвать через MCP

### [x] ШАГ 2.7: Opus ревью Navisworks интеграции — DONE (6/10, 5 P0 блокеров)
Спавнить Opus:
- Прочитать все файлы navisworks-mcp/
- Оценить качество, найти баги, предложить улучшения
- Результат: NAVISWORKS_REVIEW.md со score

### [x] ШАГ 2.8: DONE — 5 P0 блокеров исправлены Отработка замечаний Opus — ЗАПУЩЕН (navisworks-p0-fix: 0c048528)
- Исправить все P0/P1 из NAVISWORKS_REVIEW.md
- Финальный E2E тест
- Commit + push

---

## БЛОК 3: Утренний отчёт

### [x] ШАГ 3.0: DONE — Отчёт Господину
Когда все шаги завершены — написать в Telegram подробный отчёт:
- Что сделано по revit-openclaw
- Что сделано по Navisworks
- Итоговые score Opus
- Что требует внимания (если есть)
- Следующие шаги

---

## ПРАВИЛА ВЫПОЛНЕНИЯ

1. **Один шаг = один checkpoint** (`python tools/ops.py checkpoint save ...`)
2. **После каждого шага** → git commit обоих репо
3. **Не переходить к следующему** пока текущий не PASS
4. **При блокере** → записать в BLOCKERS.md + перейти к следующему шагу
5. **При падении агента** → перезапустить с checkpoint
6. **Токены не экономить** — лучше подробно чем быстро
7. **Тесты обязательны** — нет теста = не закрыто

---

## CHECKLIST

### Блок 1: revit-openclaw
- [x] 1.0 tbc-indexer (2081 постов)
- [ ] 1.1 Opus ревью (запущен)
- [ ] 1.2 Отработка замечаний
- [ ] 1.3 E2E финальный тест
- [ ] 1.4 pyRevit sync

### Блок 2: Navisworks
- [ ] 2.0 Исследование (Opus)
- [ ] 2.1 План интеграции
- [ ] 2.2 Фаза 0: COM подключение
- [ ] 2.3 Фаза 1: Базовые инструменты
- [ ] 2.4 Фаза 2: Clash Detection
- [ ] 2.5 Фаза 3: Quantification
- [ ] 2.6 Фаза 4: MCP интеграция
- [ ] 2.7 Opus ревью Navisworks
- [ ] 2.8 Отработка замечаний

### Блок 3: Финал
- [ ] 3.0 Утренний отчёт Господину
