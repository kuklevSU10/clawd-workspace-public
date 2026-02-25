# BIM Semantic Layer — Отчёт об улучшении

**Дата:** 2026-02-23  
**Файл:** `bim-semantic-layer/global_patterns.json`  
**Статус:** ✅ ВЫПОЛНЕНО

---

## Итоги

| Метрика | До | После |
|---|---|---|
| Паттернов | **62** | **77** |
| Поле `priority` | ❌ отсутствует | ✅ у всех 77 |
| Поле `negative_keywords` | ❌ отсутствует | ✅ у всех 77 |
| Тест-кейсов | 0 | **40** |

---

## Исправленные конфликты

### Конфликт 1: «марш»
**Проблема:** Слово «марш» было в keywords у `structural_beam` → лестничные марши классифицировались как балки.

**Решение:**
- `structural_beam`: удалено `'марш'` из keywords
- `stair_concrete`: добавлены keywords: `лестничный марш`, `марш лм`, `лм-`, `лм_`, `ступень`, `лестница бетон`
- `stair_concrete` переставлен **ВЫШЕ** `structural_beam` в массиве (индекс 11 vs 12) — теперь проверяется раньше
- `structural_beam`: добавлены `negative_keywords: ["лестничный", "марш лм"]`

### Конфликт 2: «профиль»
**Проблема:** Общее слово «профиль» было в keywords у `metal_structure` → профили ГКЛ (Кнауф) попадали в металлоконструкции.

**Решение:**
- `metal_structure`: удалено `'профиль'`, добавлены специфичные: `профиль мк`, `металлопрофиль`, `профиль стальной`
  - Уже были: `двутавр`, `швеллер` — оставлены
  - `negative_keywords: ["гкл", "кнауф"]`
- `gypsum_partition`: добавлены keywords: `ud профиль`, `cd профиль`, `uw профиль`, `cw профиль`, `профиль гкл`, `профиль кнауф`

---

## Поля priority и negative_keywords

Добавлены во все 77 паттернов. Ключевые значения:

| Паттерн | priority | negative_keywords |
|---|---|---|
| stair_concrete | 20 | [] |
| hollow_brick | 20 | ["облицов"] |
| smoke_exhaust | 20 | [] |
| fire_damper | 20 | [] |
| solid_brick | 18 | ["облицов"] |
| gypsum_partition | 15 | [] |
| vapor_barrier | 15 | [] |
| window_sill | 15 | [] |
| corrugated_sheet | 15 | [] |
| low_current | 15 | [] |
| lightning_protection | 15 | [] |
| expanded_clay_concrete | 15 | [] |
| plaster_coating | 12 | [] |
| bitumen_roofing | 12 | [] |
| structural_beam | 10 | ["лестничный", "марш лм"] |
| metal_structure | 10 | ["гкл", "кнауф"] |
| bms_automation | 10 | [] |
| baseboard | 8 | [] |
| primer_paint | 8 | [] |
| *остальные* | 10 | [] |

---

## 15 новых паттернов

### Архитектурные (7)
| id | label | unit | priority |
|---|---|---|---|
| plaster_coating | Штукатурка | m2 | 12 |
| primer_paint | Грунтовка/покраска | m2 | 8 |
| vapor_barrier | Пароизоляция | m2 | 15 |
| window_sill | Подоконники | pcs | 15 |
| baseboard | Плинтус | m | 8 |
| corrugated_sheet | Профлист | m2 | 15 |
| bitumen_roofing | Мягкая кровля | m2 | 12 |

### Конструктивные (3)
| id | label | unit | priority |
|---|---|---|---|
| hollow_brick | Кирпич пустотелый | m3 | 20 |
| solid_brick | Кирпич полнотелый | m3 | 18 |
| expanded_clay_concrete | Керамзитобетон | m3 | 15 |

### Инженерные системы (5)
| id | label | unit | priority |
|---|---|---|---|
| smoke_exhaust | Дымоудаление | m | 20 |
| low_current | Слаботочные системы | m | 15 |
| lightning_protection | Молниезащита | pcs | 15 |
| bms_automation | Автоматика BMS | pcs | 10 |
| fire_damper | Противопожарные клапаны | pcs | 20 |

---

## Результат проверки JSON

```
✅ JSON валиден
✅ Паттернов: 77
✅ stair_concrete idx=11, structural_beam idx=12 (порядок правильный)
✅ Все 77 паттернов имеют поле 'priority'
✅ Все 77 паттернов имеют поле 'negative_keywords'
```

---

## Файлы

- `bim-semantic-layer/global_patterns.json` — основной файл (77 паттернов)
- `bim-semantic-layer/test_cases.json` — тест-кейсы (40 кейсов)
