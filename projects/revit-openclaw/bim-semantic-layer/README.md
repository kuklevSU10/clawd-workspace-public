# BIM Semantic Layer

Умный слой поверх сырых данных Revit для revit-mcp сервера.
Превращает сырые BIM-данные в строительно-осмысленную информацию.

## Инструменты

### `bim_catalog` — Каталог всей модели
Сканирует 30+ категорий Revit и возвращает все типы элементов с объёмами/площадями/длинами.

```python
# Сканировать всё (30+ категорий, 6 батч-запросов)
result = await bim_catalog()

# Только выбранные категории + параметры типов
result = await bim_catalog(categories=["Walls", "Floors"], include_params=True)
```

**Возвращает:**
```json
{
  "Walls": {
    "total_count": 1240,
    "total_volume_m3": 890.5,
    "total_area_m2": 4450.0,
    "types": [
      {"name": "ГСБ-50-D400", "count": 87, "volume_m3": 43.5, "area_m2": 870.0}
    ]
  },
  "_meta": {"total_elements": 5420, "categories_with_data": 12}
}
```

---

### `bim_inspect` — Полный дамп параметров (как RevitLookup)
Выгружает ВСЕ параметры экземпляра и типа элемента.

```python
# По ID элемента
result = await bim_inspect(element_id=12345)

# По имени типа
result = await bim_inspect(type_name="ГСБ-50-D400", category="Walls")

# По ID типа
result = await bim_inspect(type_id=67890)
```

**Возвращает:**
```json
{
  "element_id": 12345,
  "type_name": "ГСБ-50-D400",
  "category": "Walls",
  "level": "1 этаж",
  "location": {"x": 10.5, "y": 20.3, "z": 0.0},
  "instance_params": {"Height": 3.0, "Area": 12.6, ...},
  "type_params": {"Width": 0.05, "Function": "Interior", ...}
}
```

---

### `bim_search` — Умный поиск по параметрам
Ищет элементы с фильтрами и может подсветить их в Revit.

```python
# Найти все стены из ГСБ толщиной 50см на 1 этаже
result = await bim_search(
    category="Walls",
    filters=[
        {"param": "type_name", "op": "contains", "value": "ГСБ"},
        {"param": "width", "op": "gte", "value": 0.05},
        {"param": "level", "op": "eq", "value": "1 этаж"},
    ],
    colorize=True,
    color="red",
)
```

**Операторы:** `contains`, `not_contains`, `eq`, `neq`, `gt`, `lt`, `gte`, `lte`, `is_empty`, `not_empty`

**Специальные параметры:** `type_name`, `level`, `volume`, `area`, `width`, `length`

---

### `bim_summary` — Семантическая сводка модели
Группирует все типы по строительному смыслу используя `global_patterns.json`.

```python
# Полная сводка
result = await bim_summary()

# Только конструктив
result = await bim_summary(mode="structural")

# Только ОВиК
result = await bim_summary(mode="mep")
```

**Возвращает:**
```json
{
  "structural": {
    "monolith": {
      "label": "Монолитный железобетон",
      "total_volume_m3": 1240.5,
      "breakdown": [...]
    },
    "masonry_aac": {"label": "Газосиликатные блоки", ...}
  },
  "mep": {...},
  "architectural": {...},
  "_unrecognized": [{"category": "Walls", "type_name": "КЭП-12", "count": 3}]
}
```

---

## global_patterns.json

База знаний строительных паттернов. **62 паттерна** в 6 группах:

| Группа | Паттернов | Примеры |
|--------|-----------|---------|
| `structural.*` | 13 | монолит, ГСБ, кирпич, плиты, сваи, колонны |
| `architectural.*` | 20 | двери, окна, витражи, лестницы, гипсокартон |
| `mep.*` | 17 | воздуховоды, трубы, кабельные лотки, щиты |
| `generic.*` | 1 | нераспознанные элементы |

### Топ-10 паттернов:
1. **monolith_concrete** — монолит, ж/б, B25/B30, C20/C25
2. **aac_block** — ГСБ, газосиликат, D300/D400/D500
3. **brick_ceramic** — кирпич керамический, кладка
4. **gypsum_partition** — ГКЛ, ГВЛ, Кнауф, гипсокартон
5. **duct** — воздуховод, вентканал
6. **pipe_water** — ХВС, ГВС, водопровод
7. **pipe_heating** — отопление, теплоноситель
8. **floor_slab** — плита перекрытия, ПП, ПК
9. **structural_column** — колонна, пилон, стойка
10. **metal_structure** — МК, двутавр, швеллер

### Добавление паттернов
Отредактируй `global_patterns.json`:
```json
{
  "id": "my_pattern",
  "label": "Моё описание",
  "group": "structural.custom",
  "keywords": ["ключевое слово 1", "ключевое слово 2"],
  "regex": ["\\d{3}мм"],
  "unit": "m3",
  "categories": ["Walls", "Floors"]
}
```

---

## Технические детали

- Код выполняется как **IronPython** внутри Revit через execute_code API
- Единицы: футы → метры автоматически (FT3_TO_M3=0.0283168, FT2_TO_M2=0.092903)
- `bim_catalog` делает **6 батч-запросов** по 5 категорий (избегает timeout)
- `bim_search` фильтрует через Python conditions в цикле (не Revit API filters)
- `bim_summary` использует паттерны поверх данных bim_catalog (7 запросов к Revit)
- Все ошибки на уровне элемента перехватываются `try/except` — битые модели не ломают
