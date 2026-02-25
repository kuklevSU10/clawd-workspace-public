# ФАЗА 6 — ЗАПИСЬ В SHEETS + ФИНАЛЬНЫЙ ОТЧЁТ
## Универсальный шаблон
## Версия: 1.0 | 2026-02-20

---

> **Цель Фазы 6:**
> После прохождения Opus QA (Phase 5 = PASS или CONDITIONAL PASS):
> 1. Записать финальные цены в Google Sheets (ВОР заказчика)
> 2. Сформировать список RFI-вопросов (05_questions.md)
> 3. Создать итоговый отчёт по разделу (06_report.md)
> 4. Сохранить checkpoint завершения

---

## РАЗДЕЛ 1 — ВХОД / ВЫХОД

### Входные данные
- `04_pricing_results_vN.json` — финальные цены (утверждены Opus QA)
- `02_vor_enriched.json` — позиции с enrichment данными
- Google Sheets ID из TENDER_CONFIG.md
- Opus QA вердикт из `opus_reviews/phase5_qa.md`

### Выходные данные
- Google Sheets: столбец "Цена" заполнен по всем позициям раздела
- `05_questions.md` — RFI список (конфликты BIM/VOR + вопросы)
- `06_report.md` — итоговый отчёт по разделу
- Checkpoint: `python tools/ops.py checkpoint save --project ... --label "Phase 6 done"`

---

## РАЗДЕЛ 2 — ЗАПИСЬ В GOOGLE SHEETS

### 2.1 Поиск столбца "Цена"

```python
import json, requests, time

SPREADSHEET_ID = "..."  # из TENDER_CONFIG.md
TOKEN = get_oauth_token()  # из .gworkspace/.gworkspace-credentials.json

def find_price_column(sheet_name="Позиции заказчика"):
    """Найти столбец с ценой в заголовке."""
    r = requests.get(
        f"https://sheets.googleapis.com/v4/spreadsheets/{SPREADSHEET_ID}/values/'{sheet_name}'!A1:Z1",
        headers={"Authorization": f"Bearer {TOKEN}"},
        params={"valueRenderOption": "FORMATTED_VALUE"},
        timeout=15
    )
    headers = r.json().get("values", [[]])[0]
    for i, h in enumerate(headers):
        if "цена" in h.lower() or "price" in h.lower():
            return chr(65 + i)  # колонка буквой
    return None  # нет → пишем в новый столбец
```

### 2.2 Поиск строки по коду позиции

```python
def find_row_by_code(code: str, sheet_name="Позиции заказчика") -> int:
    """Найти строку в Sheets по коду позиции."""
    # Читаем колонку A (коды) батчами по 500 строк
    for offset in range(1, 5000, 500):
        r = requests.get(
            f"https://sheets.googleapis.com/v4/spreadsheets/{SPREADSHEET_ID}"
            f"/values/'{sheet_name}'!A{offset}:A{offset+499}",
            headers={"Authorization": f"Bearer {TOKEN}"},
            timeout=15
        )
        rows = r.json().get("values", [])
        for i, row in enumerate(rows):
            if row and str(row[0]).strip() == str(code).strip():
                return offset + i
    return -1  # не найдено
```

### 2.3 Batch update цен

```python
def write_prices_to_sheets(positions: list, price_col: str, sheet_name="Позиции заказчика"):
    """
    Записать цены в Google Sheets для всех позиций.
    positions: [{num: "1.1.3.1", price: 4200}, ...]
    """
    value_ranges = []
    not_found = []
    
    for pos in positions:
        row = find_row_by_code(pos["num"], sheet_name)
        if row == -1:
            not_found.append(pos["num"])
            continue
        
        cell = f"'{sheet_name}'!{price_col}{row}"
        value_ranges.append({
            "range": cell,
            "values": [[pos["price"]]]
        })
    
    if value_ranges:
        r = requests.post(
            f"https://sheets.googleapis.com/v4/spreadsheets/{SPREADSHEET_ID}/values:batchUpdate",
            headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
            json={
                "valueInputOption": "USER_ENTERED",
                "data": value_ranges
            },
            timeout=30
        )
        print(f"Updated {len(value_ranges)} cells, not found: {not_found}")
    
    return not_found
```

### 2.4 Правила записи
- Цены округлять до целых рублей
- Формат: числовой (не текст!)
- После записи — проверить: перечитать 5 случайных ячеек
- Логировать каждое обновление в WORK_LOG.md

---

## РАЗДЕЛ 3 — ФОРМИРОВАНИЕ RFI (05_questions.md)

### 3.1 Типы вопросов

```python
RFI_TYPES = {
    "BIM_CONFLICT": "Конфликт BIM/VOR — расхождение объёмов >10%",
    "MATERIAL_CONFLICT": "Конфликт материала — ПД и ВОР указывают разные материалы",
    "NO_AVR": "Нет аналога в АВР базе — цена экспертная, требует подтверждения",
    "SCOPE_UNCLEAR": "Объём работ неясен — неполное описание в ВОР",
    "PRICE_ABOVE_MARKET": "Цена выше рыночного максимума — риск отклонения",
}
```

### 3.2 Автоматическая генерация RFI

```python
def generate_rfi(positions: list, qa_results: list) -> list:
    """Сгенерировать список вопросов по позициям."""
    questions = []
    
    for pos in positions:
        # BIM/VOR расхождение > 10%
        if abs(pos.get("bim_diff_pct", 0)) > 10:
            direction = "меньше" if pos["bim_diff_pct"] < 0 else "больше"
            questions.append({
                "type": "BIM_CONFLICT",
                "position": pos["num"],
                "text": f"{pos['num']} {pos['name'][:40]}: "
                        f"ВОР {direction} BIM на {abs(pos['bim_diff_pct']):.0f}% "
                        f"(BIM={pos['bim_volume']}, VOR={pos['volume']} м2). "
                        f"Уточните причину и подтвердите объём."
            })
        
        # Конфликт материала (из enrichment)
        if pos.get("material_conflict"):
            questions.append({
                "type": "MATERIAL_CONFLICT",
                "position": pos["num"],
                "text": pos["material_conflict"]
            })
        
        # Нет аналога в АВР
        if "expert" in pos.get("price_source", ""):
            questions.append({
                "type": "NO_AVR",
                "position": pos["num"],
                "text": f"{pos['num']}: нет аналога в АВР, цена {pos['price']} р/м2 — "
                        f"экспертная оценка. Запросите КП у поставщика."
            })
    
    return questions
```

### 3.3 Формат 05_questions.md

```markdown
# RFI Вопросы | [Тендер] | [Раздел]
## Дата: YYYY-MM-DD

---

## КРИТИЧЕСКИЕ (требуют ответа до подачи)

### RFI-001: [тип]
**Позиция:** 1.1.3.2  
**Вопрос:** ...  
**Варианты ответа:**  
- А) [вариант 1] → тогда объём X  
- Б) [вариант 2] → тогда объём Y  
**Срок:** до [дата]

---

## ВАЖНЫЕ (уточнить при заключении договора)
...

## ИНФОРМАЦИОННЫЕ (фиксируем для протокола)
...

---

## СВОДКА
- Критических: N
- Важных: N  
- Итого: N
```

---

## РАЗДЕЛ 4 — ФИНАЛЬНЫЙ ОТЧЁТ (06_report.md)

### 4.1 Структура отчёта

```markdown
# ИТОГОВЫЙ ОТЧЁТ — [Тендер] | [Раздел] | [Дата]

## 1. СВОДКА
| Параметр | Значение |
|----------|---------|
| Тендер | ЖК Муза, Мангазея |
| Раздел | Кладка (внутренние стены и перегородки) |
| Позиций | 12 |
| Общий объём | 5 063 м2 |
| **Итого** | **23.12 млн руб** |
| Средняя цена | 4 568 р/м2 |
| Дата расценки | YYYY-MM-DD |
| Opus QA | PASS / CONDITIONAL PASS |

## 2. КЛЮЧЕВЫЕ ПОЗИЦИИ (>5% бюджета)
| Позиция | Объём | Цена | Сумма | % бюджета |
|---------|-------|------|-------|-----------|
| КСЦ 190мм | 2311 м2 | 4200 | 9.71 млн | 42% |
| ГСБ 200мм К1 | 633 м2 | 5342 | 3.38 млн | 15% |
...

## 3. РЫНОЧНАЯ ПОЗИЦИЯ
- Средняя цена 4568 р/м2 vs рынок 4000–5000 → [нижняя/средняя/верхняя] треть
- Opus QA: [N] PASS, [N] WARN, [N] FAIL

## 4. РИСКИ И ОСОБЕННОСТИ
- КСЦ 190мм — нет в АВР, экспертный расчёт. Рекомендовать КП от 2+ поставщиков.
- Шахты 1.1.3.2 — VOR на 29% больше BIM (602 vs 465 м2). RFI открыт.
- ПГПв 80мм — нет аналога в АВР, рыночный минимум+10%. Уточнить у СМР.

## 5. РЕКОМЕНДАЦИИ
1. [действие 1]
2. [действие 2]

## 6. СЛЕДУЮЩИЕ ШАГИ
- [ ] Получить ответы на RFI (N вопросов)
- [ ] Согласовать с технологом по КСЦ 190мм
- [ ] Запросить КП на D600 250мм EI45
```

---

## РАЗДЕЛ 5 — ЧЕКЛИСТ ВЫПОЛНЕНИЯ Phase 6

```
[x] Opus QA PASS (или CONDITIONAL PASS одобрен Господином)
[ ] Цены записаны в Google Sheets (N позиций)
[ ] Проверка: перечитать 5 случайных ячеек из Sheets ✓
[ ] 05_questions.md создан (N вопросов)
[ ] 06_report.md создан (резюме + риски)
[ ] WORK_LOG.md обновлён
[ ] Checkpoint сохранён: python tools/ops.py checkpoint save ...
[ ] Господин уведомлён о завершении
```

---

## РАЗДЕЛ 6 — ШАБЛОН ЗАДАНИЯ ДЛЯ АГЕНТА (Phase 6)

```
Ты — агент Phase 6 (Запись в Sheets + Отчёт).

ВХОД:
- 04_pricing_results_vN.json — финальные цены
- 02_vor_enriched.json — enriched позиции
- Sheets ID: {SPREADSHEET_ID}
- Sheet name: "Позиции заказчика"
- Price column: найти самостоятельно или {PRICE_COL}

ЗАДАЧИ (строго последовательно):
1. Прочитать 04_pricing_results_vN.json (список позиций и цен)
2. Для каждой позиции: найти строку по коду в Sheets, записать цену
3. Проверить запись: перечитать 3 ячейки
4. Сгенерировать 05_questions.md (RFI из bim_diff_pct > 10% + material_conflict)
5. Написать 06_report.md (шаблон выше)
6. Обновить WORK_LOG.md
7. Сохранить checkpoint

ПРАВИЛА ЗАПИСИ:
- Пиши инкрементально: 50-80 строк → Write → следующий блок
- НЕ exec python -c "..." — только через файл
- НЕ накапливать в памяти
```
