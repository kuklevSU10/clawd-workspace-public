# CPI Etap 1: Decomposer — Final Report

**Date:** 2026-02-19
**Status:** DONE
**Duration:** ~20 min (development) + 108s (test run)

---

## 1. What Was Created

### 1.1 Decomposition Schema
**File:** `projects/cpi/decomposition_schema.json`

JSON Schema (draft-07) defining the structure of a decomposed VOR position:
- `section` — 12 construction sections (кладка, монолит, фасад, отделка, кровля, гидроизоляция, овик, электро, сантехника, благоустройство, демонтаж, прочее)
- `work_type` / `work_category` — work classification
- `main_material` — primary material with FTS5 search terms (with `*` suffix)
- `secondary_materials` — additional materials (mortar, mesh, fasteners, etc.)
- `parameters` — extracted dimensions, element type, inclusion flags
- `unit` — measurement unit
- `search_hints` — pre-built FTS5 terms for avr.db, materials.db, m29.db

### 1.2 System Prompt + Few-Shot Examples
**Files:**
- `projects/cpi/prompts/decompose_system.txt` — system prompt with DB context, FTS5 rules, data quirks
- `projects/cpi/prompts/decompose_examples.json` — 7 few-shot examples covering:
  1. Masonry: brick wall 250mm
  2. Monolithic: reinforced concrete wall 200mm
  3. Finishing: mechanized plastering
  4. Waterproofing: horizontal roofing membrane
  5. Masonry: SKC lightweight block wall 190mm
  6. HVAC: air heating unit installation
  7. Facade: double-glazed curtain wall filling

### 1.3 WorkDecomposer (decomposer.py)
**File:** `projects/cpi/decomposer.py`

Core class `WorkDecomposer`:
- OpenRouter API integration (POST to openrouter.ai/api/v1/chat/completions)
- Model: `anthropic/claude-sonnet-4-6`
- Batch processing: 15 positions per API call
- 3 retries with exponential backoff
- JSON response parsing with markdown fence stripping
- Robust error handling with empty decomposition fallback
- Statistics tracking (api_calls, cached_hits, total_items)

### 1.4 Decomposition Cache
**Embedded in:** `projects/cpi/decomposer.py` (class `DecompositionCache`)
**Database:** `data/cpi_cache.db`

SQLite cache with table `decomposition_cache`:
- `hash` (SHA256 of normalized text) — PRIMARY KEY
- `original` — original VOR text
- `decomposition` — JSON result
- `model` — model used
- `created_at` — ISO timestamp

Cache check happens before API call; results stored after successful decomposition.

---

## 2. Test Results

### 2.1 Test Configuration
- 20 diverse positions from avr.db (4 masonry, 3 landscaping, 2 monolithic, 2 finishing, 2 waterproofing, 4 facade, 2 other, 1 HVAC)
- Model: anthropic/claude-sonnet-4-6
- Batch size: 15 + 5

### 2.2 Performance
| Metric | Value |
|---|---|
| Total positions | 20 |
| Valid decompositions | 20/20 (100%) |
| API calls | 2 |
| Total time | 107.9s |
| Avg time per position | ~5.4s |
| Cache entries created | 20 |

### 2.3 Quality Assessment
All 20 positions decomposed with:
- Valid section assignment: 20/20
- Material identified: 20/20
- Search hints populated: 20/20
- Unit identified: 20/20

### 2.4 Section Distribution
| Section | Count |
|---|---|
| кладка | 4 |
| фасад | 4 |
| благоустройство | 3 |
| монолит | 2 |
| отделка | 2 |
| гидроизоляция | 2 |
| прочее | 2 |
| овик | 1 |

### 2.5 Notable Observations
1. **"Зимнее удорожание"** correctly classified as монолит (winter premium for concrete) with противоморозные добавки as material
2. **Duplicate positions** (items 1 and 3 — same work, different dates) decomposed identically — good for cache efficiency
3. **"Прочее" section** used for door installations (дверные блоки) — acceptable, could be refined to "отделка" in future
4. **FTS5 terms** consistently use `*` suffix — ready for database queries

---

## 3. Known Issues / Improvements

### 3.1 Minor Issues
- "Установка дверных блоков" classified as "прочее" — consider adding "столярные работы" or mapping to "отделка"
- Some FTS5 terms may need tuning after Etap 2 testing (actual search hit rates)
- `includes_material` parameter not always deterministic — depends on VOR phrasing

### 3.2 Future Improvements
- Add confidence score per decomposition
- Validate search_hints against actual DB content in Etap 2
- Consider using cheaper model (GPT-4o-mini) for large batches once prompt is proven stable
- Add synonym dictionary (КСЦ -> кирпич силикатный, ГСБ -> газобетон) as post-processing

---

## 4. Files Created

| File | Description |
|---|---|
| `projects/cpi/decomposition_schema.json` | JSON Schema for decomposition |
| `projects/cpi/prompts/decompose_system.txt` | LLM system prompt |
| `projects/cpi/prompts/decompose_examples.json` | 7 few-shot examples |
| `projects/cpi/decomposer.py` | WorkDecomposer + DecompositionCache |
| `projects/cpi/test_positions_20.json` | 20 test positions |
| `projects/cpi/etap1_test_raw.json` | Raw decomposition results |
| `projects/cpi/etap1_test_results.md` | Formatted test results |
| `data/cpi_cache.db` | Cache database (20 entries) |

---

## 5. Ready for Etap 2

Decomposer output provides everything needed for Etap 2 (Three Searchers):
- `search_hints.avr_terms` -> LabourSearch (avr.db)
- `search_hints.material_terms` -> MaterialSearch (materials.db)
- `search_hints.m29_terms` -> NormSearch (m29.db)
- `parameters.includes_material` -> price calculation logic
- `unit` -> filtering by measurement unit

The 20 cached decompositions can be reused for Etap 2 testing without additional API calls.


---

## 6. Дополнение (v3): Тест на реальных данных AVR

**Запуск:** cpi-etap1-v3, 2026-02-19
**Источник:** SELECT DISTINCT "Вид_работ" FROM avr LIMIT 20

### Результат

| Параметр | Значение |
|---|---|
| Позиций | 20 |
| Успешно | 20/20 (100%) |
| Из кэша | 2 |
| API вызовов | 2 (batch 15 + batch 5) |
| Время | 69 сек |

### Распределение по разделам

| Раздел | Кол-во |
|---|---|
| отделка | 6 |
| благоустройство | 4 |
| кровля | 3 |
| овик | 3 |
| прочее | 3 |
| монолит | 1 |

### Наблюдения по реальным данным

Первые 20 DISTINCT позиций из AVR — преимущественно "Армирование" (алфавитный порядок).
Это стресс-тест однотипных работ. Декомпозитор корректно разграничил:
- армирование стяжки vs армирование основания
- материал: арматура vs сетка дорожная
- локация: кровля / кровля автостоянки / квартиры, МОП / временные дороги
- номер слоя: 1-й vs 2-й
- период в скобках (09.23г) — игнорируется, не влияет на декомпозицию

Спорный случай: поз. 11 "Армирование сеткой дорожной (09.19г)" без контекста — раздел "прочее".
В реальной расценке нужна секция ВОР для точной классификации.

### Файлы v3

- `projects/cpi/avr_20_positions.json` — 20 позиций из SELECT DISTINCT
- `projects/cpi/etap1_avr_raw.json` — сырые JSON результаты декомпозиции
- `projects/cpi/etap1_test_results.md` — детальный Markdown-разбор
