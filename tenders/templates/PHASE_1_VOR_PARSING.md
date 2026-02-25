# ФАЗА 1 — ПАРСИНГ ВОР
## Универсальный шаблон | Раздел: Кладка
## Версия: 2.0 (ФИНАЛЬНАЯ — семантический подход)

---

> **Цель Фазы 1:**
> Прочитать ВОР заказчика, идентифицировать реальные рабочие позиции
> (не заголовки, не итоговые строки), извлечь материал и объёмы.
>
> Выход: `01_vor_raw.json` — чистый список позиций с объёмами из ВОР.

---

## РАЗДЕЛ 0 — ПРИНЦИП: СЕМАНТИКА, НЕ КЛЮЧЕВЫЕ СЛОВА

### 0.1 Проблема keyword-подхода

```python
# ПЛОХО — хрупкий keyword-подход:
if col_f == "Заказчик":           # сломается если другой формат Sheets
    is_position = True

if "кладка" in section_header:   # сломается если раздел называется иначе
    include_section = True

MATERIAL_MAP = {"кирпич": "Кирпич", "газобетон": "ГСБ"}  # 80% покрытия
```

**Проблемы:**
- Привязка к конкретной структуре Sheets — не универсально
- Список ключевых слов всегда неполный
- Не понимает смысл: "Ячеистый бетон автоклавного твердения D500" = газобетон, но keyword "газобетон" не найдёт

### 0.2 Решение — двухэтапный подход

```
Этап 1: Структурные сигналы (быстро, дёшево)
        Есть числовой код? + Есть единица? + Есть объём > 0?
        → Кандидат в позиции

Этап 2: Семантическая классификация (для сомнительных случаев)
        LLM/embeddings: "Это описание реальной строительной работы или итог/заголовок?"
        → Финальное решение
```

### 0.3 Правило объёмов

```
ОБЪЁМЫ ТОЛЬКО ИЗ ВОР! Никаких "уточнений" из BIM или ПД.
BIM/ПД используем ТОЛЬКО для сравнения и флагов.
Расхождение >20% → флаг → передать в Фазу 3 (вопрос в NB).
```

---

## РАЗДЕЛ 1 — ИДЕНТИФИКАЦИЯ ПОЗИЦИЙ

### 1.1 Структурные сигналы (первичный фильтр)

```python
import re

VALID_UNITS = {
    "м2", "м²", "кв.м", "м.кв.",   # площадь
    "м3", "м³", "куб.м", "м.куб.", # объём
    "м", "м.п.", "пог.м",          # длина
    "шт", "шт.", "штук",           # штуки
    "кг", "т", "тн",               # вес
    "компл", "компл."               # комплект
}

def is_position_structural(row: dict) -> bool:
    """
    Проверить структурные признаки позиции.
    Не зависит от конкретных значений в ячейках.
    """
    code   = str(row.get("code", "") or "").strip()
    unit   = str(row.get("unit", "") or "").strip().lower()
    volume = row.get("volume")
    name   = str(row.get("name", "") or "").strip()

    # Код: любой формат X.X или X.X.X или X.X.X.X
    has_code = bool(re.search(r'\d+\.\d+', code)) if code else False

    # Единица: из стандартного набора
    has_unit = (unit.replace(" ", "").lower() in
                {u.replace(" ", "").lower() for u in VALID_UNITS})

    # Объём: положительное число
    try:
        has_volume = float(volume) > 0
    except (TypeError, ValueError):
        has_volume = False

    # Имя: не пустое, не служебное
    is_meaningful = len(name) > 5

    return has_code and has_unit and has_volume and is_meaningful
```

### 1.2 Смысловой фильтр (отсечь не-работы)

```python
# Строки-итоги, заголовки, пустышки — их отсекаем по СМЫСЛУ имени
NON_WORK_PATTERNS = [
    r'^итого',
    r'^всего',
    r'^в том числе',
    r'^раздел\b',
    r'^подраздел\b',
    r'^глава\b',
    r'^том\b',
    r'^НДС\b',
    r'^накладные',
    r'^прибыль',
    r'^сметная',
]

def is_non_work_row(name: str) -> bool:
    """Вернуть True если строка — итог/заголовок/служебная."""
    n = name.strip().lower()
    return any(re.match(p, n, re.IGNORECASE) for p in NON_WORK_PATTERNS)


def is_position(row: dict) -> bool:
    """
    Финальная классификация: это реальная рабочая позиция?
    """
    if is_non_work_row(row.get("name", "")):
        return False
    return is_position_structural(row)
```

### 1.3 Семантическая классификация (для edge cases)

Когда `is_position()` даёт сомнительный результат — использовать LLM:

```python
def classify_with_llm(rows_batch: list, client) -> list:
    """
    rows_batch: список [{code, name, unit, volume}, ...]
    Возвращает список {"is_work_item": bool, "reason": str}
    """
    prompt = """Ты классифицируешь строки из сметы/ВОР строительного объекта.
Для каждой строки определи: это реальная рабочая позиция (описывает конкретную работу)?
Или это заголовок раздела / итоговая строка / служебная информация?

Строки для классификации (JSON):
""" + json.dumps(rows_batch, ensure_ascii=False) + """

Ответь JSON-массивом: [{"idx": 0, "is_work_item": true/false, "reason": "..."}, ...]
Отвечай только JSON, без пояснений."""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )
    return json.loads(response.choices[0].message.content)
```

---

## РАЗДЕЛ 2 — СЕМАНТИЧЕСКОЕ ИЗВЛЕЧЕНИЕ МАТЕРИАЛА

### 2.1 Проблема keyword-словаря

```python
# ПЛОХО: пропустит нестандартные наименования
MATERIAL_MAP = {"газобетон": "ГСБ", "кирпич": "Кирпич"}

# Пропустит:
# "ячеистый бетон автоклавного твердения D500 625×200×250"
# "блоки из AAC класс B3.5"
# "кладочные изделия из силикатного ячеистого бетона"
```

### 2.2 Многоуровневое извлечение (regex → семантика)

```python
# Уровень 1: regex для очевидных случаев (80% покрытие)
MATERIAL_REGEXES = [
    # Газобетон — любые обозначения
    (r'D[456]\d{2}|автоклав|ячеист|газобетон|aac\b|ytong|bonolit|инси',
     "ГСБ (газобетон автоклавный)"),

    # КСЦ/КСР/керамзитобетон
    (r'\bКС[ЦР]\b|керамзитобетон|ksz|кср ',
     "КСЦ (керамзитобетонный блок)"),

    # Кирпич керамический
    (r'кирпич(?!\s+силикат)|керамический кирпич|250.65|ГОСТ 530',
     "Кирпич (керамический)"),

    # Силикатный кирпич
    (r'силикат|silicate',
     "Кирпич (силикатный)"),

    # ПГП / пазогребневый
    (r'пгп\b|пазогребн|knauf silentboard',
     "ПГПв (пазогребневая плита)"),
]

def extract_material_regex(name: str) -> str | None:
    n = name.lower()
    for pattern, mat_name in MATERIAL_REGEXES:
        if re.search(pattern, n, re.IGNORECASE):
            return mat_name
    return None


# Уровень 2: LLM для остальных (20% edge cases)
def extract_material_llm(name: str, client) -> str:
    prompt = f"""Определи строительный материал кладочных работ из наименования позиции сметы.
Позиция: "{name}"

Ответь ТОЛЬКО одним из: Кирпич | Газобетон | КСЦ | ПГПв | Силикатный_кирпич | Другой
Не давай пояснений, только название."""
    r = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )
    return r.choices[0].message.content.strip()


def extract_material(name: str, client=None) -> dict:
    """Основная функция: regex первым, LLM для неясных."""
    mat = extract_material_regex(name)

    if mat is None:
        if client:
            mat = extract_material_llm(name, client)
        else:
            mat = "Неопределён"

    # Извлечь толщину
    m = re.search(r'(\d{2,3})\s*мм', name, re.IGNORECASE)
    thickness = m.group(1) + "мм" if m else None

    # Класс прочности
    density_m = re.search(r'[Dd](\d{3,4})', name)
    density   = f"D{density_m.group(1)}" if density_m else None

    return {
        "mat_type":  mat,
        "thickness": thickness,
        "density":   density
    }
```

### 2.3 Семантическое определение раздела

```python
# НЕ искать конкретные слова в заголовке раздела.
# Определять раздел по СМЫСЛУ имён позиций.

SECTION_EMBEDDINGS_EXAMPLES = {
    "Кладка":    ["перегородки из кирпича", "газобетонные блоки", "кладка стен",
                  "пазогребневые плиты", "ячеистый бетон"],
    "Кровля":    ["рулонная гидроизоляция", "металлочерепица", "кровельный пирог",
                  "утеплитель кровли", "водосток"],
    "Монолит":   ["бетон класса", "опалубка", "арматура", "плита перекрытия",
                  "монолитная стена", "железобетон"],
    "Фасад":     ["вентилируемый фасад", "штукатурный фасад", "навесная система",
                  "облицовочная плитка", "утепление фасада"],
    "ОВИК":      ["трубопровод", "вентиляция", "канализация", "отопление",
                  "воздуховод", "радиатор"],
    "Электрика": ["кабель", "провод", "щит", "автоматический выключатель",
                  "электроустановочные изделия"],
}

def detect_section_semantic(pos_name: str, emb_fn) -> str:
    """
    Определить раздел по смыслу имени позиции через embeddings.
    """
    q_emb = emb_fn(pos_name)
    best_section, best_score = "Неизвестно", 0.0

    for section, examples in SECTION_EMBEDDINGS_EXAMPLES.items():
        # Средний embedding примеров раздела
        section_emb = np.mean([emb_fn(ex) for ex in examples[:3]], axis=0)
        score = cosine_similarity(q_emb, section_emb)
        if score > best_score:
            best_score, best_section = score, section

    return best_section if best_score > 0.50 else "Неизвестно"
```

---

## РАЗДЕЛ 3 — BIM СРАВНЕНИЕ И ФЛАГИ

### 3.1 Правило: ВОР = источник истины

```python
VOLUME_SOURCE = "VOR"  # Никогда не брать объём из BIM!

# BIM нужен только для:
# 1. Выявить расхождения → флаг → RFI в Фазе 3
# 2. Подтвердить что позиция правильно идентифицирована
```

### 3.2 Флаги расхождений

```python
BIM_THRESHOLDS = {
    "ok":     0.05,   # ±5%  — в норме
    "yellow": 0.20,   # ±20% — обратить внимание
    "red":    float("inf")  # >20% — обязательный RFI
}

def bim_flag(vor_vol: float, bim_vol: float | None) -> dict:
    if bim_vol is None:
        return {"bim_volume": None, "bim_diff_pct": None, "bim_flag": "no_bim"}

    diff_pct = (vor_vol - bim_vol) / bim_vol * 100

    if abs(diff_pct) <= BIM_THRESHOLDS["ok"] * 100:
        flag = "ok"
    elif abs(diff_pct) <= BIM_THRESHOLDS["yellow"] * 100:
        flag = "yellow"
    else:
        flag = "red"

    return {
        "bim_volume":  bim_vol,
        "bim_diff_pct": round(diff_pct, 1),
        "bim_flag":    flag
    }
```

### 3.3 Конфликты материала (ПД vs ВОР)

```python
def detect_material_conflict(
    vor_name: str, pd_description: str
) -> dict | None:
    """
    Выявить конфликт материала между ВОР и проектной документацией.
    Возвращает None если конфликта нет.
    """
    vor_mat = extract_material_regex(vor_name)
    pd_mat  = extract_material_regex(pd_description)

    if vor_mat and pd_mat and vor_mat != pd_mat:
        return {
            "conflict": True,
            "vor_material":  vor_mat,
            "pd_material":   pd_mat,
            "severity":      "HIGH",
            "action":        "RFI обязателен перед расценкой"
        }
    return None
```

---

## РАЗДЕЛ 4 — ПОЛНЫЙ АЛГОРИТМ ПАРСИНГА

```python
def parse_vor_full(sheet_rows: list, bim_data: dict = None,
                   use_llm: bool = True, openai_client=None) -> list:
    """
    Полный парсинг ВОР.

    sheet_rows: строки из Google Sheets (любой структуры)
    bim_data:   {code: volume} из BIM (опционально)
    use_llm:    использовать ли LLM для edge cases
    """
    positions = []
    current_section = "Неизвестно"
    edge_cases      = []  # строки для LLM-классификации

    for i, row in enumerate(sheet_rows):
        name = str(row.get("name", "") or "").strip()
        if not name:
            continue

        # Обновить текущий раздел (если это заголовок)
        if looks_like_section_header(row):
            current_section = name
            continue

        # Структурная проверка
        if not is_position(row):
            # Сохранить для LLM если сомнительно
            if is_ambiguous(row):
                edge_cases.append((i, row))
            continue

        # Основная запись
        pos = build_position(row, current_section, bim_data)
        positions.append(pos)

    # LLM-проверка edge cases (если нужна)
    if use_llm and edge_cases and openai_client:
        batch = [{"idx": i, "code": r.get("code",""),
                  "name": r.get("name",""), "unit": r.get("unit",""),
                  "volume": r.get("volume","")} for i, r in edge_cases]
        llm_results = classify_with_llm(batch, openai_client)
        for res in llm_results:
            if res.get("is_work_item"):
                row = edge_cases[res["idx"]][1]
                pos = build_position(row, current_section, bim_data)
                pos["classified_by_llm"] = True
                pos["llm_reason"] = res.get("reason", "")
                positions.append(pos)

    return sorted(positions, key=lambda p: p.get("num", ""))


def build_position(row: dict, section: str, bim_data: dict) -> dict:
    """Построить полный объект позиции."""
    volume = float(row.get("volume", 0))
    mat    = extract_material(row.get("name", ""))
    bim    = bim_flag(volume, (bim_data or {}).get(row.get("code")))

    return {
        "row":       row.get("row_index"),
        "num":       str(row.get("code", "")).strip(),
        "name":      row.get("name", "").strip(),
        "unit":      row.get("unit", "").strip(),
        "volume":    volume,
        "section":   section,
        "note":      row.get("note", ""),
        "mat_type":  mat["mat_type"],
        "thickness": mat["thickness"],
        "density":   mat.get("density"),
        **bim,
        # Заготовки для следующих фаз:
        "nb_material": "", "nb_brand": "", "nb_requirements": "", "nb_volume_doc": None,
        "price": None, "price_source": "", "confidence": None, "questions": []
    }


def looks_like_section_header(row: dict) -> bool:
    """Это заголовок раздела (не рабочая позиция)?"""
    code   = str(row.get("code", "") or "")
    volume = row.get("volume")
    # Заголовок: нет объёма или объём ноль, и нет числового кода позиции
    has_vol = False
    try:
        has_vol = float(volume) > 0
    except (TypeError, ValueError):
        pass
    return not has_vol and not re.search(r'\d+\.\d+\.\d+', code)


def is_ambiguous(row: dict) -> bool:
    """Сомнительная строка — стоит проверить LLM."""
    # Есть имя и объём, но нет кода — может быть позицией без стандартного кода
    code = str(row.get("code", "") or "")
    name = str(row.get("name", "") or "").strip()
    try:
        vol = float(row.get("volume", 0)) > 0
    except:
        vol = False
    return vol and len(name) > 10 and not re.search(r'\d+\.\d+', code)
```

---

## РАЗДЕЛ 5 — ЧТЕНИЕ ИЗ GOOGLE SHEETS

```python
def read_vor_from_sheets(spreadsheet_id: str, sheet_name: str,
                          token: str, columns: dict) -> list:
    """
    Читать ВОР из Google Sheets.

    columns: маппинг семантических полей на колонки Sheets.
    Пример: {"code": "D", "name": "F", "unit": "G", "volume": "J"}
    НЕ требует конкретной структуры — гибкий маппинг.
    """
    col_to_idx = {c: ord(c.upper()) - ord('A') for c in columns.values()}

    enc = urllib.parse.quote(f"'{sheet_name}'!A1:Z7679")
    r   = requests.get(
        f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/{enc}",
        headers={"Authorization": f"Bearer {token}"},
        params={"valueRenderOption": "FORMATTED_VALUE"},
        timeout=60
    )
    raw_rows = r.json().get("values", [])

    result = []
    for i, row in enumerate(raw_rows):
        obj = {"row_index": i + 1}
        for field, col_letter in columns.items():
            idx = col_to_idx.get(col_letter, -1)
            obj[field] = row[idx].strip() if (0 <= idx < len(row)) else ""
        result.append(obj)

    return result
```

---

## РАЗДЕЛ 6 — ФОРМАТ 01_vor_raw.json

```json
{
  "meta": {
    "tender":       "muza_kladka",
    "source_sheet": "ВОР заказчика",
    "date_parsed":  "2026-02-20",
    "total_rows":   2847,
    "positions_found": 12,
    "semantic_llm_used": false
  },
  "positions": [
    {
      "row":          15,
      "num":          "1.1.1.1",
      "name":         "Перегородки из кирпича полнотелого толщ. 120 мм",
      "unit":         "м2",
      "volume":       427.32,
      "section":      "Внутренние стены и перегородки",
      "note":         "",
      "mat_type":     "Кирпич (керамический)",
      "thickness":    "120мм",
      "density":      null,
      "bim_volume":   405.10,
      "bim_diff_pct": 5.5,
      "bim_flag":     "yellow",
      "nb_material":  "",
      "nb_brand":     "",
      "price":        null,
      "questions":    []
    }
  ]
}
```

---

## РАЗДЕЛ 7 — КОНФИГУРАЦИЯ ДЛЯ TENDER_CONFIG.md

Каждый тендер задаёт свой маппинг колонок (не зависит от структуры):

```yaml
# В TENDER_CONFIG.md
SHEETS_COLUMNS:
  code:   "D"    # колонка с кодом/номером позиции
  name:   "F"    # наименование
  unit:   "G"    # единица измерения
  volume: "J"    # объём (итого по секциям или общий)
  note:   "I"    # примечания

# Опционально — объёмы по секциям:
VOLUME_COLUMNS:
  "Паркинг":   "J"
  "Секция 1":  "K"
  "Секция 2":  "L"
  "Секция 3":  "M"
  "Секция 4":  "N"
```

---

## РАЗДЕЛ 8 — ЧЕКЛИСТ

```
[ ] TENDER_CONFIG.md заполнен: SHEETS_COLUMNS + SPREADSHEET_ID
[ ] Подключение к Google Sheets проверено (get_token)
[ ] Парсинг: is_position() отработал, нет false positives/negatives
[ ] Материалы извлечены: mat_type заполнен у всех позиций
[ ] Толщина извлечена: thickness заполнена у всех позиций
[ ] BIM сравнение: bim_flag у каждой позиции (ok/yellow/red/no_bim)
[ ] Конфликты ПД/ВОР задокументированы → вопросы для Фазы 3
[ ] 01_vor_raw.json создан, len(positions) == ожидаемое кол-во
[ ] Визуальная сверка 3–5 позиций с оригинальным Sheets
[ ] Чекпоинт: ops.py checkpoint save
[ ] → Фаза 2 (NB обогащение)
```

---

## РАЗДЕЛ 9 — ЗАДАНИЕ ДЛЯ SONNET-AGENT

```
Ты Sonnet-Agent. Задача: распарсить ВОР раздела {SECTION}.
Используй PHASE_1_VOR_PARSING.md как главный справочник.

КЛЮЧЕВЫЕ ПРИНЦИПЫ:
1. Идентификация позиций — по структурным сигналам (код + единица + объём > 0)
   НЕ по значению конкретной ячейки вроде "Заказчик"
2. Материал — по regex (Раздел 2.2), LLM для неясных
3. Раздел — по смыслу имён позиций, не по заголовку
4. Объём — ТОЛЬКО из ВОР. BIM только для флагов.

ВХОДНЫЕ ДАННЫЕ:
  Spreadsheet ID:   {SPREADSHEET_ID}
  Лист:             {SHEET_NAME}
  Маппинг колонок:  {COLUMNS_MAPPING}

ПЛАН:
1. Write tmp_vor_parse.py (функции из Раздела 4)
2. Читать лист → отфильтровать позиции
3. Извлечь материал/толщину для каждой
4. Сравнить с BIM если есть
5. Записать: Write("{TENDER_DIR}/01_vor_raw.json", ...) инкрементально
6. Проверить: кол-во позиций = ожидаемому?

ФИНАЛ: "ГОТОВО. Найдено N позиций, матриал извлечён у N."
```

---

## РАЗДЕЛ 10 — НАВИГАЦИЯ

| Ищешь | Раздел |
|-------|--------|
| Почему не keyword-подход | Раздел 0 |
| is_position() (структурный + смысловой) | Раздел 1 |
| LLM-классификация edge cases | Раздел 1.3 |
| extract_material (regex + LLM) | Раздел 2.2 |
| Семантическое определение раздела | Раздел 2.3 |
| BIM флаги | Раздел 3 |
| Полный алгоритм | Раздел 4 |
| Чтение из Sheets (гибкий маппинг) | Раздел 5 |
| Формат 01_vor_raw.json | Раздел 6 |
| Конфиг тендера | Раздел 7 |

---

*PHASE_1_VOR_PARSING.md v2.0 — финальная версия*
*Принцип: парсинг по смыслу, не по ключевым словам и структуре таблицы*
