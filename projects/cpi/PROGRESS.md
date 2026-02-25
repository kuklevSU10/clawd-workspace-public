# CPI — Progress Tracker

> Обновляется АГЕНТОМ после каждого шага. Если агент упал — смотри сюда.

## Общий прогресс

| Этап | Статус | Агент | Начало | Конец |
|---|---|---|---|---|
| 0. Подготовка данных | DONE | cpi-etap0 | 2026-02-19 19:45 | 19:55 |
| 1. Декомпозитор | DONE | cpi-etap1-v2 | 2026-02-19 20:05 | 20:25 |
| 2. Три поисковика | DONE | cpi-etap2 | 2026-02-19 21:00 | 21:15 |
| 3. Калькулятор + Валидатор | DONE | cpi-etap3 | 2026-02-20 | 2026-02-20 |
| 4. Оркестратор + Отчёт | DONE | cpi-etap4 | 2026-02-20 | 2026-02-20 |
| 5. Тестирование | DONE | cpi-etap5 | 2026-02-20 | 2026-02-20 |

## Этап 0: Подготовка данных

- [x] 0.1.1 FTS5 для avr.db — DONE (147K rows, 4.87s rebuild)
- [x] 0.1.2 FTS5 для materials.db — DONE (82K rows, 0.77s rebuild)
- [x] 0.1.3 FTS5 для m29.db — DONE (93K rows, 1.98s rebuild)
- [x] 0.2.1 Нормализация чисел avr.db (6 колонок) — DONE (100% конверсия)
- [x] 0.2.2 Нормализация чисел materials.db (6 колонок) — DONE (100% конверсия)
- [x] 0.2.3 Нормализация чисел m29.db (5 колонок) — DONE (100% конверсия)
- [x] 0.3.1 Тестовые запросы avr — DONE
- [x] 0.3.2 Тестовые запросы materials — DONE
- [x] 0.3.3 Тестовые запросы m29 — DONE
- [x] 0.3.4 Отчёт etap0_report.md — DONE

## Этап 1: Декомпозитор

- [x] 1.1 Схема декомпозиции (JSON формат) — DONE (decomposition_schema.json, 12 секций, 8 параметров)
- [x] 1.2 Промпт с few-shot примерами — DONE (system prompt + 7 examples: кладка x2, монолит, отделка, гидроизол, ОВИК, фасад)
- [x] 1.3 Батчевый парсинг (decomposer.py) — DONE (WorkDecomposer class, OpenRouter API, batch 15, 3 retries)
- [x] 1.4 Кэш (cache.db) — DONE (DecompositionCache class in decomposer.py, SHA256 key, data/cpi_cache.db)
- [x] 1.5 Тест: SELECT DISTINCT Вид_работ FROM avr LIMIT 20 — DONE (20/20 valid, 69s, 2 API calls; etap1_test_results.md обновлён; etap1_avr_raw.json)
- [x] 1.6 Отчёт etap1_report.md — DONE (files created, 20/20 test pass, ready for Etap 2)

## Этап 2: Три поисковика

- [x] 2.1 MaterialSearch (material_search.py) — DONE (FTS5 cascade 3 levels, median aggregation, unit filter)
- [x] 2.2 NormSearch (norm_search.py) — DONE (FTS5 cascade, group by material, median norm)
- [x] 2.3 LabourSearch (labour_search.py) — DONE (FTS5 cascade, upper third P67, unit filter, find_historical)
- [x] 2.4 Каскадный поиск (3 уровня) — DONE (built into each searcher as _cascade_search method)
- [x] 2.5 Тест каждого поисковика (20 запросов) — DONE (20/20 all found, 0.47s total, reports written)

## Этап 3: Калькулятор + Валидатор

- [x] 3.1 PriceCalculator (calculator.py) — DONE (PriceBreakdown + 3 cascade methods + robust pricing + unit conversion)
- [x] 3.2 HistoricalValidator (validator.py) — DONE (ValidationResult + color coding + red flags + percentile comparison)
- [x] 3.3 Confidence scoring — DONE (base*data*match formula in both calculator.py and validator.py, deviation penalty, flag penalty)
- [x] 3.4 Тест на 20 позициях (полный цикл) — DONE (1 GREEN, 3 YELLOW, 16 RED; 0.87s; root cause: avr stores labour-only, calculator sums total)

## Этап 4: Оркестратор + Отчёт

- [x] 4.1 CPIOrchestrator (orchestrator.py) — DONE (458 lines, price_single + price_batch + price_vor + Excel/CSV parser)
- [x] 4.2 CPIReporter (reporter.py) — DONE (to_markdown, to_detailed_markdown, to_json, summary; color coding)
- [x] 4.3 Test: price_single on 5 positions — DONE (5/5 priced, 2 YELLOW 3 RED, 100% coverage, avg 47% conf)

## Этап 5: Тестирование

- [x] 5.1 ЖК Muza (12 positions) — DONE (12/12 priced, 100% coverage, 45% avg conf, 3 GREEN 1 YELLOW 8 RED, 0.7s)
- [x] 5.2 Analiz rezultatov — DONE (5/12 adekvatny, root cause: norma m3 vs m2 konversiya, etap5_analysis.md)
- [x] 5.3 Itogovyj otchet CPI — DONE (FINAL_REPORT.md: arkhitektura, testy, ogranicheniya, sleduyushchiye shagi)

---

## При падении агента

1. Coordinator читает этот файл
2. Находит последний отмеченный [x] шаг
3. Перезапускает агента с СЛЕДУЮЩЕГО шага
4. Агент НЕ переделывает уже сделанное
