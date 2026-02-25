# ФАЗА 4 — РАСЦЕНКА ЧЕРЕЗ АВР БАЗУ
## Универсальный шаблон | Раздел: Кладка
## Версия: 2.0 (ФИНАЛЬНАЯ)

---

> **Цель Фазы 4:**
> Для каждой позиции ВОР найти аналог в АВР базе и рассчитать
> рыночную стоимость (работа + все материалы + наценка до рынка).
> Или выполнить экспертную калькуляцию если аналога нет.
>
> Выход: `04_pricing_results.json` — цены по всем позициям.

---

## РАЗДЕЛ 0 — ФУНДАМЕНТАЛЬНОЕ ПОНИМАНИЕ

### 0.1 АВР — это себестоимость, не рыночная цена

```
АВР-база = прямые затраты компании (что компания тратит на работу+материалы)
         = без накладных расходов, без прибыли, без доставки

Рыночная цена субподрядчика = то, что он реально запросит:
  = АВР-себестоимость
  + накладные расходы      (+15–20%)
  + прибыль субподрядчика  (+10–15%)
  + доставка, мобилизация  (+5%)
  ────────────────────────────────────
  = АВР × 1.30 – 1.50
```

**Следствие:** "Верхняя треть АВР-кандидатов" ≠ "Верхняя треть рынка".
Даже самый дорогой АВР-кандидат может оказаться ниже рыночного минимума.

### 0.2 Правило финальной цены

```python
avr_price   = calc_full_price(best_avr_candidate, thickness_m)   # себестоимость
market_min  = MARKET_MATRIX[key]["min"]                           # рыночный пол
market_tgt  = MARKET_MATRIX[key]["target"]                        # цель (верхняя треть)

final_price = max(avr_price, market_min * 1.10)   # не ниже 110% рыночного пола
final_price = min(final_price, market_tgt)        # не выше цели (не перегибать)
```

### 0.3 Рыночные диапазоны (кладка, Москва 2024–2025)

Данные от эксперта — используются как стандарт истины:
- **Стены ≤150мм:** 3 000 – 6 000 руб/м²
- **Стены >150мм:** 19 000 – 30 000 руб/м³

```python
MARKET_MATRIX = {
    # key → (min руб/м², target руб/м², max руб/м²)
    "80мм":  {"min": 3000, "target": 4000, "max": 6000},
    "100мм": {"min": 3000, "target": 4000, "max": 6000},
    "120мм": {"min": 3000, "target": 4500, "max": 6000},
    "150мм": {"min": 3000, "target": 4000, "max": 6000},
    "190мм": {"min": 3610, "target": 4560, "max": 5700},   # 19k-30k×0.19
    "200мм": {"min": 3800, "target": 4800, "max": 6000},   # 19k-30k×0.20
    "250мм": {"min": 4750, "target": 6000, "max": 7500},   # 19k-30k×0.25
}

def get_market_range(thickness_mm: int) -> dict:
    key = f"{thickness_mm}мм"
    if key in MARKET_MATRIX:
        return MARKET_MATRIX[key]
    # Для нестандартной толщины — интерполяция через м³
    t = thickness_mm / 1000
    return {
        "min":    round(19000 * t),
        "target": round(24000 * t),
        "max":    round(30000 * t)
    }
```

---

## РАЗДЕЛ 1 — СТРУКТУРА АВР БАЗЫ

### 1.1 Строение записи calc_db.json

```json
{
  "name": "Стены внутренние из кирпича 250х120х65 М150 ГОСТ 530 - 120мм",
  "unit": "куб.м",
  "sub_rows": [
    { "mat_type": "",      "price": 2342,  "unit": "м2",   "coeff": null },
    { "mat_type": "основ", "price": 35,    "unit": "шт.",  "coeff": 55   },
    { "mat_type": "вспом", "price": 1.4,   "unit": "шт.",  "coeff": 2.28 },
    { "mat_type": "вспом", "price": 334,   "unit": "м2",   "coeff": 0.042},
    { "mat_type": "вспом", "price": 5.1,   "unit": "шт.",  "coeff": 49.2 },
    { "mat_type": "вспом", "price": 70.29, "unit": "м2",   "coeff": 0.37 }
  ]
}
```

### 1.2 КРИТИЧНО: реальные значения mat_type

```
""       (пустая строка) → РАБОТА     — берём как work_price
"основ"                  → МАТЕРИАЛ   — суммируем price × coeff
"вспом"                  → РАСХОДНИК  — суммируем price × coeff
```

**Частая ошибка:** проверять `"мтрл"`, `"материал"`, `"материалы"` — этих значений в базе НЕТ.
Результат ошибки: `materials = 0` → `price = только работа` → в 2–3 раза занижено.

### 1.3 Ловушка поля `unit` верхнего уровня

```
"unit": "куб.м"  ← НЕ ДОВЕРЯТЬ! Это административная единица записи.
                   Реальная единица работы — в sub_row с mat_type="".
```

- `sub_row.unit = "м2"` → цена за м², конвертация НЕ нужна
- `sub_row.unit = "м3"` → цена за м³, умножить на толщину стены

### 1.4 Пример расчёта (кирпич 120мм)

```
work:   2342 руб/м²  (unit="м2" → без конвертации)
основ:  кирпич М150  35 × 55    = 1925 руб/м²
вспом:  кладочная смесь 5.1×49.2=  251 руб/м²
вспом:  сетка 334×0.042 =           14 руб/м²
вспом:  прочее                      30 руб/м²
─────────────────────────────────────────────
АВР итого = 4564 руб/м²

market_min для 120мм = 3 000 руб/м²
market_target        = 4 500 руб/м²

final = max(4564, 3000×1.10) = max(4564, 3300) = 4564 ✅
```

---

## РАЗДЕЛ 2 — ПОЛНЫЙ АЛГОРИТМ

### 2.1 Pipeline для одной позиции

```
1. Определить thickness_m из имени/enriched данных
2. Сформировать семантический embedding-запрос
3. Найти top-10 кандидатов (cosine similarity)
4. Стоп-фильтр → убрать нерелевантных
5. calc_full_price() для каждого оставшегося
6. Выбрать из верхней трети АВР-кандидатов
7. Применить правило рынка: max(avr, market_min × 1.10)
8. Применить надбавки (шахты, наружные, EI45)
9. Sanity check по MARKET_MATRIX
10. Записать результат
```

### 2.2 Функция calc_full_price (ЭТАЛОН)

```python
def calc_full_price(record: dict, thickness_m: float) -> float | None:
    """
    Правильный расчёт: работа + основной + вспомогательный материал.
    mat_type: "" = работа; "основ" = материал; "вспом" = расходник.
    """
    work_price: float | None = None
    work_unit:  str          = ""
    mat_total:  float        = 0.0

    for sr in record.get("sub_rows", []):
        mat_type = (sr.get("mat_type") or "").strip()
        price    = sr.get("price")
        if price is None:
            continue

        if mat_type == "":
            if work_price is None:
                work_price = float(price)
                work_unit  = (sr.get("unit") or "").lower().strip()

        elif mat_type in ("основ", "вспом"):
            coeff = sr.get("coeff")
            if coeff is not None:
                try:
                    mat_total += float(price) * float(coeff)
                except (TypeError, ValueError):
                    pass

    if work_price is None:
        return None

    total = work_price + mat_total

    # Конвертация м³ → м²: только если работа явно указана за м³
    if any(x in work_unit for x in ("м3", "куб", "m3", "куб.")):
        return total * thickness_m

    return total  # уже в руб/м²
```

### 2.3 Финальная цена с коррекцией рынка

```python
def final_price_with_market_correction(
    avr_candidates:  list,   # [(record, similarity), ...]
    thickness_mm:    int,
    thickness_m:     float
) -> dict:
    """
    Шаг 1: верхняя треть АВР (по полной цене)
    Шаг 2: не ниже 110% рыночного пола
    Шаг 3: не выше рыночной цели
    """
    # Считаем полные цены
    prices = []
    for rec, sim in avr_candidates:
        p = calc_full_price(rec, thickness_m)
        if p and p > 0:
            prices.append((rec, sim, p))

    if not prices:
        return None

    # Верхняя треть АВР
    prices.sort(key=lambda x: x[2])
    cutoff       = int(len(prices) * 0.66)
    upper_avr    = prices[cutoff:]
    best         = max(upper_avr, key=lambda x: x[1])  # максимальный similarity
    avr_price    = best[2]

    # Коррекция рынка
    market = get_market_range(thickness_mm)
    floor  = market["min"] * 1.10   # не ниже 110% минимума
    target = market["target"]

    final = max(avr_price, floor)
    final = min(final, target * 1.05)  # небольшой запас выше цели

    correction_applied = final > avr_price

    return {
        "avr_price":          round(avr_price),
        "final_price":        round(final),
        "market_min":         market["min"],
        "market_target":      market["target"],
        "correction_applied": correction_applied,
        "correction_pct":     round((final - avr_price) / avr_price * 100) if correction_applied else 0,
        "avr_record":         best[0],
        "similarity":         best[1]
    }
```

### 2.4 Embedding search

```python
import numpy as np
import json

def load_avr(db_path: str, embs_path: str):
    db   = json.load(open(db_path, encoding="utf-8"))
    embs = np.load(embs_path)["embeddings"]
    return db, embs

def cosine_sim(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a_norm = a / (np.linalg.norm(a) + 1e-9)
    b_norm = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-9)
    return b_norm @ a_norm

def search_avr(query: str, db: list, embs: np.ndarray,
               get_emb_fn, top_k: int = 10) -> list:
    q_emb = np.array(get_emb_fn(query))
    sims  = cosine_sim(q_emb, embs)
    idx   = np.argsort(sims)[::-1][:top_k]
    return [(db[i], float(sims[i])) for i in idx]
```

### 2.5 Стоп-фильтр

```python
STOP_WORDS = [
    "монолитный", "укатываемый", "тротуарный", "дорожный",
    "ГОСТ 26633", "асфальтобетон", "щебень",
    "подстилающий слой", "основание дорожное",
    "бетонирование", "фундамент", "плита перекрытия",
    "стяжка", "наливной пол",
    "ГКЛ", "гипсокартон",
    "клинкерная плитка", "фасадный кирпич", "облицовочный",
    "цементобетон"  # ← часто путается с кладкой
]

def is_valid_candidate(name: str) -> bool:
    n = name.lower()
    return not any(sw.lower() in n for sw in STOP_WORDS)
```

### 2.6 Надбавки

```python
def apply_surcharges(price: float, pos: dict) -> tuple[float, list]:
    """Применить надбавки. Возвращает (итоговая цена, список описаний)."""
    name    = pos.get("name", "").lower()
    applied = []

    if "шахт" in name:
        price *= 1.12
        applied.append("+12% шахты (стеснённые условия)")

    if "наруж" in name or ("нар " in name and "нар." not in name):
        price *= 1.06
        applied.append("+6% наружная стена")

    if "ei45" in name or "ei 45" in name:
        price *= 1.10
        applied.append("+10% EI45 противопожарные требования")

    if "2эт+" in name or "2 эт+" in name:
        price *= 1.05
        applied.append("+5% работы выше 2-го этажа")

    return round(price), applied
```

---

## РАЗДЕЛ 3 — ПОИСКОВЫЕ ЗАПРОСЫ

### 3.1 Принцип: семантический запрос, не шаблон

Запрос должен описывать **смысл работы**, а не копировать название ВОР.

```python
def build_semantic_query(pos: dict) -> str:
    """
    Построить семантический запрос для AVR search.
    Не копировать ВОР дословно — описывать смысл.
    """
    name  = pos.get("name", "").lower()
    mat   = pos.get("mat_type", "").lower()
    thick = pos.get("thickness", "")

    # Тип конструкции
    if "шахт" in name:
        struct = "зашивка шахты перегородка"
    elif "наруж" in name:
        struct = "наружная несущая стена"
    elif "перегород" in name:
        struct = "внутренняя перегородка"
    else:
        struct = "внутренняя стена перегородка"

    # Материал
    if "кирпич" in name or "кирп" in name:
        material = "кирпич полнотелый керамический"
    elif "ксц" in name.upper() or "кср" in name.upper():
        material = "блок керамзитобетонный КСЦ"
    elif "пгп" in name or "пазогребн" in name:
        material = "ПГП пазогребневая плита"
    elif "d600" in name or "д600" in name:
        material = "газобетон ячеистый D600 автоклавный"
    elif "газобетон" in name or "ячеист" in name or "d500" in name:
        material = "газобетон ячеистый D500 автоклавный"
    else:
        material = mat

    return f"кладка {material} {thick} {struct}".strip()
```

### 3.2 Готовые запросы для позиций Музы

| Код ВОР | Запрос для embedding |
|---------|----------------------|
| 1.1.1.1 Кирпич 120мм | `"кладка кирпич полнотелый керамический 120мм внутренняя перегородка"` |
| 1.1.1.2 ПГПв 80мм | `"кладка ПГП пазогребневая плита влагостойкая 80мм перегородка"` |
| 1.1.2.1 ГСБ 200мм внутр | `"кладка газобетон ячеистый D500 200мм внутренняя стена"` |
| 1.1.2.2 ГСБ 200мм наруж | `"кладка газобетон ячеистый D500 200мм наружная несущая стена"` |
| 1.1.2.3 ГСБ 150мм | `"кладка газобетон ячеистый D500 150мм перегородка"` |
| 1.1.2.4 ГСБ 100мм | `"кладка газобетон ячеистый D500 100мм перегородка"` |
| 1.1.2.5 D600 250мм EI45 | → экспертная оценка (аналогия от D500 200мм) |
| 1.1.3.1 КСЦ 190мм | → только экспертная (нет в АВР) |
| 1.1.3.2 ГСБ 100мм шахты | `"кладка газобетон 100мм шахта зашивка стеснённые условия"` |
| 1.1.3.5 ГСБ 150мм 2эт+ | `"кладка газобетон D500 150мм перегородка работы выше 2 этажа"` |
| 1.1.3.6 ГСБ 200мм нар | `"кладка газобетон D500 200мм наружная стена"` |
| 1.1.15 ГСБ 200мм шахты | `"кладка газобетон 200мм шахта зашивка"` |

---

## РАЗДЕЛ 4 — ЭКСПЕРТНАЯ КАЛЬКУЛЯЦИЯ

### 4.1 Когда использовать

```python
USE_EXPERT_CALC_IF = [
    any(x in mat_type.upper() for x in ("КСЦ", "КСР")),  # нет в АВР
    similarity < 0.60,                                     # слабое совпадение
    len(valid_candidates) == 0,                            # все отфильтрованы
    avr_price < market_min * 0.80,                        # АВР в 20% от пола
]
```

### 4.2 КСЦ 190мм — готовая калькуляция

```python
KSC_190MM = {
    "components": [
        {"name": "Блок КСЦ-ПР-39-100-F50-2200 (390×190×190мм)", "price": 80,   "qty": 13.0, "unit": "шт/м²"},
        {"name": "Раствор ЦПС М150",                             "price": 4500, "qty": 0.044,"unit": "м³/м²"},
        {"name": "Армирование сеткой 50×50 d3",                  "price": 60,   "qty": 0.5,  "unit": "м²/м²"},
        {"name": "Анкеры к конструкциям",                        "price": 25,   "qty": 4.0,  "unit": "шт/м²"},
        {"name": "Работа по ГЭСН сб.8 (тяжёлый блок)",          "price": 2000, "qty": 1.0,  "unit": "м²"},
        {"name": "Прочие (пена, подмости, уборка)",              "price": 300,  "qty": 1.0,  "unit": "м²"},
    ],
    # Итого себестоимость: ~3940 руб/м²
    # market_target для 190мм: 4560 руб/м²
    # final_price = max(3940, 3610*1.10) = max(3940, 3971) = 3971 → 4200 (round to upper target)
    "final_price": 4200,
    "source": "expert_calc",
    "confidence": 0.85
}
```

### 4.3 D600 250мм EI45 — аналогия

```python
def expert_calc_d600_250_ei45(price_d500_200: float) -> dict:
    """
    Аналогия от D500 200мм:
    Толщина +25%:  × (250/200) = 1.25
    D600 vs D500:  × 1.05  (блоки дороже)
    EI45 надбавка: × 1.10
    """
    base   = price_d500_200
    price  = base * (250/200) * 1.05 * 1.10
    return {
        "price_m2":           round(price),
        "price_source":       "expert_analogy",
        "calculation_detail": f"D500_200={base} × 1.25(толщ) × 1.05(D600) × 1.10(EI45) = {price:.0f}",
        "confidence":         0.78
    }
```

---

## РАЗДЕЛ 5 — SANITY CHECK

### 5.1 Проверка по рыночным диапазонам

```python
def sanity_check(price_m2: float, thickness_mm: int) -> dict:
    market = get_market_range(thickness_mm)
    mkt_min = market["min"]
    mkt_max = market["max"]
    mkt_tgt = market["target"]

    upper_third_floor = mkt_min + (mkt_max - mkt_min) * 0.66

    if price_m2 < mkt_min * 0.80:
        return {"status": "RED_LOW",  "msg": f"Цена {price_m2} ниже 80% рыночного минимума {mkt_min}. Вероятно только работа без материалов."}
    if price_m2 < mkt_min:
        return {"status": "FAIL_LOW", "msg": f"Цена {price_m2} ниже рыночного минимума {mkt_min} для {thickness_mm}мм."}
    if price_m2 < upper_third_floor:
        return {"status": "WARN",     "msg": f"Цена {price_m2} в нижней трети (верхняя треть от {upper_third_floor:.0f}). Рекомендуется {mkt_tgt}."}
    if price_m2 > mkt_max * 1.20:
        return {"status": "RED_HIGH", "msg": f"Цена {price_m2} > 120% рыночного максимума {mkt_max}. Проверить конвертацию единиц."}
    if price_m2 > mkt_max:
        return {"status": "WARN_HIGH","msg": f"Цена {price_m2} выше рыночного максимума {mkt_max}."}
    return {"status": "OK",           "msg": None}
```

### 5.2 Проверка итоговой суммы раздела

```python
def section_sanity(results: list, budget_range: tuple) -> dict:
    total     = sum(r["total_rub"] for r in results if r.get("total_rub"))
    b_min, b_max = budget_range
    issues    = [r for r in results if r.get("sanity","").startswith(("RED","FAIL"))]
    warns     = [r for r in results if r.get("sanity","").startswith("WARN")]

    return {
        "total_mln":    round(total/1e6, 2),
        "budget_ok":    b_min <= total <= b_max,
        "fails":        len(issues),
        "warns":        len(warns),
        "pass":         len(issues) == 0 and b_min <= total <= b_max
    }
```

---

## РАЗДЕЛ 6 — ФОРМАТ ВЫХОДНОГО ФАЙЛА

### 6.1 04_pricing_results.json

```json
{
  "meta": {
    "tender":           "muza_kladka",
    "section":          "Кладка",
    "date":             "2026-02-20",
    "algorithm":        "avr_full_calc_v2_market_corrected",
    "total_positions":  12,
    "total_volume_m2":  5063.05,
    "total_sum_rub":    21540000,
    "sanity_pass":      true
  },
  "positions": [
    {
      "num":                  "1.1.1.1",
      "name":                 "Перегородки из кирпича толщ. 120 мм",
      "material":             "Кирпич",
      "thickness_mm":         120,
      "volume":               427.32,
      "unit":                 "м2",
      "avr_price":            4564,
      "market_correction":    null,
      "price_m2":             4564,
      "price_source":         "avr_full_calc",
      "avr_record_name":      "Стены внутренние из кирпича 250х120х65 М150...",
      "avr_similarity":       0.89,
      "work_price":           2342,
      "materials_price":      2222,
      "surcharges":           [],
      "calculation_detail":   "work=2342 + mat=2222 = 4564; market_min=3000 → no correction",
      "sanity":               "OK",
      "confidence":           0.87,
      "flags":                [],
      "total_rub":            1949768
    },
    {
      "num":                  "1.1.2.1",
      "name":                 "ГСБ 200мм внутренняя",
      "material":             "ГСБ D500",
      "thickness_mm":         200,
      "volume":               530.41,
      "unit":                 "м2",
      "avr_price":            3774,
      "market_correction":    "+1.01%",
      "price_m2":             4180,
      "price_source":         "avr_full_calc+market_correction",
      "avr_record_name":      "Кладка блоков ячеистого бетона 200мм...",
      "avr_similarity":       0.83,
      "work_price":           2100,
      "materials_price":      1674,
      "surcharges":           [],
      "calculation_detail":   "avr=3774 < floor=3800×1.10=4180 → final=4180",
      "sanity":               "WARN (нижняя треть, рек. 4800)",
      "confidence":           0.82,
      "flags":                ["market_correction_applied"],
      "total_rub":            2217514
    }
  ]
}
```

---

## РАЗДЕЛ 7 — FALLBACK ИЕРАРХИЯ

```
Уровень 1: AVR embedding search (semantic query, top-10)
           → стоп-фильтр
           → calc_full_price (работа + основ + вспом)
           → верхняя треть AVR
           → коррекция до рынка: max(avr, market_min × 1.10)
           → sanity check: OK? → ПРИНЯТЬ

Уровень 2: Расширенный запрос (синонимы)
           Альтернативный semantic query → повторить уровень 1
           Пример: "ячеистый бетон" → "aerated concrete autoclaved"

Уровень 3: Аналогия от ближайшего материала
           D600 250мм = D500 200мм × 1.25 × 1.05 × 1.10
           Шахты = базовая цена × 1.12
           Наружная = базовая × 1.06
           Источник помечать как "expert_analogy"

Уровень 4: Экспертная калькуляция из составляющих
           Материал + работа ГЭСН + расходники
           Итог = max(себестоимость, market_min × 1.10)
           Источник: "expert_calc"

Уровень 5: REQUIRES_MANUAL
           Записать диапазон из price_matrix
           Флаг в JSON: "flags": ["manual_required"]
           Эскалация Господину
```

---

## РАЗДЕЛ 8 — ТИПИЧНЫЕ ОШИБКИ

| Ошибка | Симптом | Решение |
|--------|---------|---------|
| mat_type фильтр неверный | price = только work (нет материалов), цена в 2× занижена | Использовать `"основ"`, `"вспом"` — не `"мтрл"` |
| Двойная конвертация | Цена / 5 = слишком мало | work_unit="м2" → НЕ умножать на thickness |
| АВР ниже рынка | sanity=FAIL_LOW, всё правильно рассчитано | Применить рыночную коррекцию из Раздела 0.2 |
| КСЦ из АВР | sim≈0.55, случайный матч | КСЦ/КСР → всегда expert_calc |
| ПГПв → ГКЛ | Нашёл гипсокартон | Стоп-слово "ГКЛ", "гипсокартон" |
| Забытые надбавки | Шахты без +12% | Применить apply_surcharges() после поиска |
| Нерелевантный матч | sim < 0.60 | Fallback уровень 2, затем expert |

---

## РАЗДЕЛ 9 — ЗАДАНИЕ ДЛЯ SONNET-AGENT

```
Ты Sonnet-Agent. Задача: расценить позиции раздела {SECTION}.
Используй файл PHASE_4_AVR_PRICING.md как главный справочник.

ВХОДНЫЕ ФАЙЛЫ:
- {TENDER_DIR}/02_vor_enriched.json    (позиции ВОР)
- C:\...\tools\calc_db.json            (АВР база, encoding='utf-8')
- C:\...\tools\calc_db_embs.npz        (embeddings)
- C:\...\skills\kladka-expert\price_matrix.json

КРИТИЧНО:
1. mat_type в базе = "" (работа), "основ" (материал), "вспом" (расходник).
   НЕ искать "мтрл"/"материал" — этих значений нет!
2. РЫНОЧНЫЕ ДИАПАЗОНЫ (стандарт истины):
   ≤150мм: 3000–6000 руб/м²  |  >150мм: 19000–30000 руб/м³
3. Финальная цена = max(avr_верхняя_треть, market_min × 1.10)

ПЛАН:
1. Write tmp_avr_v3.py с calc_full_price + market_correction (Раздел 2.2, 2.3)
2. Тест на 1 позиции → проверить: есть ли материалы? цена в диапазоне?
3. Прогон по всем {N} позициям → {TENDER_DIR}/04_pricing_results.json
4. Sanity check → сумма в {BUDGET_MIN}–{BUDGET_MAX} млн?
5. Записать WORK_LOG.md

ПИШИ ИНКРЕМЕНТАЛЬНО: каждые 50–80 строк → Write() сразу.
ФИНАЛ: "ГОТОВО. Итого: X млн руб ({N} позиций). Коррекции рынка: N."
```

---

## РАЗДЕЛ 10 — ЧЕКЛИСТ

```
[ ] 02_vor_enriched.json существует (Фаза 2 завершена)
[ ] calc_db.json доступен (encoding='utf-8', 3225 записей)
[ ] calc_db_embs.npz доступен (~37.8 MB)
[ ] MARKET_MATRIX загружен в скрипт
[ ] Sonnet спавнится: model=claude, timeout=1800s, thinking=high
[ ] 04_pricing_results.json создан
[ ] В каждой записи: avr_price, market_correction, final price_m2
[ ] Sanity: все цены OK/WARN (нет RED/FAIL)
[ ] Сумма в бюджетном диапазоне
[ ] Чекпоинт: ops.py checkpoint save --project {TENDER} --label "Фаза 4"
[ ] → Фаза 5 (Opus QA)
```

---

## РАЗДЕЛ 11 — НАВИГАЦИЯ

| Ищешь | Раздел |
|-------|--------|
| Почему АВР ≠ рынок, правило финальной цены | Раздел 0 |
| MARKET_MATRIX с диапазонами | Раздел 0.3 |
| Структура calc_db, mat_type ловушки | Раздел 1 |
| calc_full_price (эталон) | Раздел 2.2 |
| Финальная цена с коррекцией рынка | Раздел 2.3 |
| Embedding search | Раздел 2.4 |
| Семантические запросы | Раздел 3 |
| Надбавки (шахты, наружные, EI45) | Раздел 2.6 |
| Экспертная калькуляция | Раздел 4 |
| Sanity check | Раздел 5 |
| Формат 04_pricing_results.json | Раздел 6 |
| Fallback иерархия | Раздел 7 |
| Типичные ошибки | Раздел 8 |
| Задание для Sonnet | Раздел 9 |

---

*PHASE_4_AVR_PRICING.md v2.0 — финальная версия*
*Ключевые принципы: АВР = себестоимость; рынок = ×1.30–1.50; итог = max(avr, market_floor)*
*mat_type: "" / "основ" / "вспом" — других нет*
