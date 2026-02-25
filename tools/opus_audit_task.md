# ЗАДАЧА: СИСТЕМНЫЙ АУДИТ ТЕНДЕРНОГО ПАЙПЛАЙНА

Ты — независимый аналитик. Господин хочет запустить новый тендер (ЖК Муза, раздел Кладка) с нуля по этой системе. Твоя задача: честно сказать — всё ли готово? Можно ли запускать?

Режим: /ultrathinking — думай глубоко, ищи дыры, не льсти.

---

## АРХИТЕКТУРА СИСТЕМЫ (MASTER_WORKFLOW)

Фазы и агенты:
- Phase 0 → Coordinator: заполнить TENDER_CONFIG + PHASE_0 раздела
- Phase 1 → Sonnet: парсинг ВОР из Google Sheets → 01_vor_raw.json
- Phase 2 → Sonnet + Opus QA: NB обогащение позиций → 02_vor_enriched.json
- Phase 3 → Sonnet + Opus QA: NB стратегический контекст → 03_context_kladka.md
- Phase 4 → Sonnet: расценка АВР → 04_pricing_results_vN.json
- Phase 5 → Opus: QA расценки → opus_reviews/phase5_qa.md
- Phase 6 → Sonnet: запись в Sheets + отчёт → 05_questions.md + 06_report.md

Coordinator (main session) между фазами:
- Читает результат агента (кратко)
- Готовит бриф для следующего агента (≤200 строк, НЕ "читай файл X")
- Сохраняет checkpoint
- При FAIL Phase 5 → max 2 итерации исправлений

Правила агентов:
- Один агент = одна атомарная задача (max 7 tool calls)
- Данные передаются через ФАЙЛЫ
- Пишут инкрементально (50-100 строк за раз, не накапливать)
- Модели: claude-sonnet-4-6 (Sonnet), claude-opus-4-6 (Opus QA)

---

## PHASE 0 — ПОДГОТОВКА

Coordinator заполняет TENDER_CONFIG.md:
- TENDER_ID, TENDER_NAME, SECTION, SHEETS_ID, NB_NOTEBOOK_ID
- EXPECTED_POSITIONS, EXPECTED_VOLUME_M2, EXPECTED_BUDGET_RUB
- CRITICAL_POSITIONS, CONFLICTS, SPECIAL_PRICING

Coordinator создаёт PHASE_0.md раздела с рыночной матрицей:
```
Кладка (руб/м²):
80мм:  мин 3000, цель 4000, макс 6000
100мм: мин 3000, цель 4000, макс 6000
120мм: мин 3000, цель 4500, макс 6000
150мм: мин 3000, цель 4000, макс 6000
190мм: мин 3610, цель 4560, макс 5700
200мм: мин 3800, цель 4800, макс 6000
250мм: мин 4750, цель 6000, макс 7500
```

---

## PHASE 1 — ПАРСИНГ ВОР

Sonnet читает Google Sheets (ВОР заказчика):
- Идентифицирует позиции по структурным сигналам (код + единица + объём > 0)
- НЕ по keyword "Заказчик"
- Извлекает: num, name, unit, volume, section, mat_type, thickness, bim_flag
- Сравнивает объёмы с BIM (если есть): флаги ok/yellow/red/no_bim
- Записывает инкрементально → 01_vor_raw.json

Формат выхода:
```json
{
  "num": "1.1.1.1",
  "name": "Кирпич полнотелый перегородки",
  "unit": "м²",
  "volume": 427.32,
  "section": "Кладка",
  "mat_type": "кирпич",
  "thickness": 120,
  "bim_volume": 341.0,
  "bim_diff_pct": -20.2,
  "bim_flag": "red"
}
```

Opus QA Phase 1: НЕ ПРЕДУСМОТРЕН (технический парсинг, проверяется чеклистом: кол-во позиций = ожидаемому).

---

## PHASE 2 — ОБОГАЩЕНИЕ NB

Sonnet для каждой позиции задаёт 3 вопроса NB:
- A: точная марка, класс, ГОСТ
- B: бренд/производитель из Vendor List
- C: требования к монтажу, армирование, узлы примыкания

Пауза 50 сек между вопросами (rate limit NB). Записывает после КАЖДОЙ позиции.
TIMEOUT spawn: N_positions × 180 × 1.5 сек (12 позиций → 3600s).

OPUS QA Phase 2 (новый блок):
- Coordinator готовит таблицу: num | nb_material | nb_brand | nb_requirements
- Opus проверяет: марка/ГОСТ есть? материал соответствует ВОР? конфликты задокументированы?
- Вердикт: PASS / CONDITIONAL PASS / FAIL
- Выход: opus_reviews/phase2_qa.md
- Параметры Opus: thinking=high, timeout=600s

---

## PHASE 3 — КОНТЕКСТ РАЗДЕЛА NB

Sonnet задаёт 10 стратегических вопросов по разделу целиком:
1. Полнота документации
2. Полный перечень материалов с ГОСТ
3. Требования к армированию
4. Противопожарные требования (EI)
5. Узлы примыкания
6. Vendor List
7. Шахты и техпомещения (конфликты ПД/ВОР)
8. Контроль качества
9. Особые условия
10. Топ рисков и RFI

OPUS QA Phase 3 (новый блок):
- Coordinator извлекает ответы на вопросы 2, 6, 7, 10 (не весь файл 116KB)
- Opus проверяет: 10 вопросов отвечены? >50KB? конфликты задокументированы? риски конкретны?
- Вердикт: PASS / CONDITIONAL PASS / FAIL
- Выход: opus_reviews/phase3_qa.md
- Параметры Opus: thinking=high, timeout=600s

---

## PHASE 4 — РАСЦЕНКА АВР

АВР-база = себестоимость (не рыночная цена!).

Алгоритм финальной цены:
```python
avr_price   = calc_full_price(best_avr_candidate, thickness_m)
market_min  = MARKET_MATRIX[key]["min"]
market_tgt  = MARKET_MATRIX[key]["target"]

final_price = max(avr_price, market_min * 1.10)   # не ниже 110% пола
final_price = min(final_price, market_tgt)         # не выше цели
```

Sonnet для каждой позиции:
1. Семантический поиск в АВР (embeddings cosine similarity)
2. Считает полную цену: работа + основной материал + вспомогательные
3. Конвертирует: р/м³ → р/м² через толщину
4. Применяет рыночную коррекцию
5. Применяет надбавки: шахты +12%, EI45 +8-12%, высота +6%, зимний +5-15%
6. Записывает в 04_pricing_results_vN.json

Для позиций без аналога в АВР: экспертная калькуляция (из PHASE_0.md, раздел СУПЕРПОЗИЦИИ).

---

## PHASE 5 — OPUS QA РАСЦЕНКИ (ГЛАВНЫЙ QA)

Opus проверяет каждую позицию:
- Берёт base_price (без надбавок) и сравнивает с рыночной матрицей
- PASS: верхняя треть = mkt_min + (mkt_max - mkt_min) * 0.66
- WARN: ниже верхней трети, но выше мин
- FAIL: ниже мин или выше макс×1.15

При FAIL: Coordinator → Sonnet: исправить конкретные позиции. Max 2 итерации.
Выход: opus_reviews/phase5_qa.md с вердиктом PASS/CONDITIONAL PASS/FAIL.

---

## PHASE 6 — SHEETS + ОТЧЁТ

Sonnet:
1. Пишет цены в Google Sheets (по коду позиции)
2. Создаёт 05_questions.md (RFI: bim_diff>10%, конфликты ПД/ВОР)
3. Создаёт 06_report.md (итоговый отчёт раздела)
4. Checkpoint сохранён

---

## ИНФРАСТРУКТУРА

- Google Sheets: MCP сервер (128 tools, авторизован)
- NotebookLM: patchright CDP через http://localhost:18800
- АВР база: tools/calc_db.json + tools/calc_db_embs.npz
- Checkpoint: python tools/ops.py checkpoint save
- Модели: claude-sonnet-4-6 (Sonnet), claude-opus-4-6 (Opus QA)

---

## ИЗВЕСТНЫЕ ПРОБЛЕМЫ (из прошлого опыта)

1. tool_use/tool_result разрыв — лечится: max 7 tool calls, checkpoint между фазами
2. Агент падает по timeout — лечится: таймауты с запасом ×1.5-2
3. Opus без брифа тратит контекст на чтение — лечится: Coordinator вставляет данные напрямую
4. Параллельные разделы — ЗАПРЕЩЕНО
5. TENDER_DEPARTMENT.md устарел (Gemini вместо Sonnet/Opus) — некритично для запуска

---

## ТВОЯ ЗАДАЧА — 5 ВОПРОСОВ

### 1. ЛОГИКА ПАЙПЛАЙНА
Фазы идут в правильном порядке? Данные корректно передаются между фазами? Есть ли circular dependencies или пропущенные зависимости?

### 2. ТАНДЕМ SONNET + OPUS
Правильно ли распределены роли? Opus QA в фазах 2, 3 — нужен ли или избыточен? Phase 1 без Opus — это дыра или нормально?

### 3. РИСКИ ЗАПУСКА
Что может сломаться при старте нового тендера? Есть ли одиночные точки отказа (SPOF)? Что не протестировано?

### 4. ПРОБЕЛЫ В ДОКУМЕНТАЦИИ
Каких инструкций не хватает? Есть ли противоречия между файлами?

### 5. ВЕРДИКТ
PASS — можно запускать
CONDITIONAL PASS — можно запускать, но исправить N вещей
FAIL — нельзя запускать, критические дыры

Будь честен. Если система сырая — скажи прямо. Господин хочет знать правду, а не комплименты.

---

Запиши результат в: C:\Users\kuklev.d.s\clawd\tenders\muza_etap1\kladka\opus_reviews\system_audit.md

Структура файла:
```
# Системный аудит тендерного пайплайна
## Дата: 2026-02-20
## Аудитор: Opus-QA

## 1. Логика пайплайна — [PASS/WARN/FAIL]
[анализ]

## 2. Тандем Sonnet+Opus — [PASS/WARN/FAIL]
[анализ]

## 3. Риски запуска — [критические / некритические]
[анализ]

## 4. Пробелы в документации — [список]
[анализ]

## 5. ИТОГОВЫЙ ВЕРДИКТ: PASS / CONDITIONAL PASS / FAIL
[обоснование + конкретные условия если CONDITIONAL]
```
