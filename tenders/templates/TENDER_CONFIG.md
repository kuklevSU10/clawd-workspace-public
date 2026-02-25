# TENDER_CONFIG.md — Параметры тендера
## ЗАПОЛНИТЬ ПЕРЕД ЗАПУСКОМ. Используется всеми фазами.

---

## БЛОК A — Идентификация

```
TENDER_ID:       muza_kladka           # уникальный slug: объект_раздел
TENDER_NAME:     ЖК Муза (Мангазея)   # полное название объекта
SECTION:         Кладка                # раздел ВОР
SECTION_SLUG:    kladka                # slug раздела (для имён файлов)
DATE_START:      2026-02-20            # дата начала работы
RESPONSIBLE:     Куклев Д.С.           # ответственный сметчик
```

---

## БЛОК B — Источники данных

```
# Google Sheets ВОР
SHEETS_ID:       12KPn73IuE0SE6S_jHvH6InTDbILfkn0EhjVpLrUHg-U
SHEETS_TAB:      ВОР тренировочный
SHEETS_RANGE:    960:1310              # строки раздела (примерно)

# NotebookLM
NB_NOTEBOOK_ID:  nb-004
NB_NAME:         106. ЖК Муза
NB_SOURCES:      105                  # количество источников

# АВР база (не меняется между тендерами)
AVR_DB:          C:\Users\kuklev.d.s\clawd\tools\calc_db.json
AVR_EMBS:        C:\Users\kuklev.d.s\clawd\tools\calc_db_embs.npz
```

---

## БЛОК C — Ожидания по объёму и бюджету

```
EXPECTED_POSITIONS:   12              # ожидаемое число позиций
EXPECTED_VOLUME_M2:   5063            # суммарный объём, м²
EXPECTED_BUDGET_RUB:  18000000        # ожидаемый бюджет раздела
BUDGET_RANGE_MIN:     14000000        # нижняя граница sanity check
BUDGET_RANGE_MAX:     22000000        # верхняя граница sanity check
```

---

## БЛОК D — Папки и файлы

```
TENDER_DIR:   C:\Users\kuklev.d.s\clawd\tenders\muza_etap1\kladka\

Файлы фаз:
  01_vor_raw.json          ← Фаза 1: распарсенный ВОР
  02_vor_enriched.json     ← Фаза 2: + NB данные
  03_context_kladka.md     ← Фаза 3: NB контекст раздела
  04_pricing_results.json  ← Фаза 4: расценка
  05_questions.md          ← Фаза 6: RFI заказчику
  06_report.md             ← Фаза 6: финальный отчёт
  WORK_LOG.md              ← Технический лог (агенты пишут)
  opus_reviews/            ← QA ревью Opus
```

---

## БЛОК E — Особенности раздела (заполнять вручную)

```
CRITICAL_POSITIONS:
  - 1.1.3.1 КСЦ 190мм — 46% бюджета, нет в АВР базе → экспертная калькуляция

CONFLICTS:
  - 1.1.3.2 шахты: ПД=кирпич 120мм, ВОР=газобетон 100мм → RFI обязателен
  - 1.1.1.2 ПГПв: BIM 341м² vs ВОР 139м² (-59%) → RFI
  - 1.1.2.5 D600 250мм: BIM 50.7м² vs ВОР 12.5м² (-75%) → RFI

SPECIAL_PRICING:
  - КСЦ 190мм: нет в АВР, экспертная 4200 руб/м²
  - Шахты: надбавка +12%
  - Наружные стены: надбавка +6%
```

---

## БЛОК F — История фаз

| Фаза | Статус | Файл | Дата | Агент |
|------|--------|------|------|-------|
| 0 | ✅ | PHASE_0_MASTER.md | 2026-02-20 | Coordinator |
| 1 | ✅ | 01_vor_raw.json | 2026-02-18 | Sonnet |
| 2 | ✅ | 02_vor_enriched.json | 2026-02-18 | Sonnet |
| 3 | ✅ | 03_context_kladka.md | 2026-02-18 | Sonnet |
| 4 | ⏳ | 04_pricing_results.json | — | Sonnet (в работе) |
| 5 | ⬜ | opus_reviews/ | — | Opus |
| 6 | ⬜ | 05_questions.md, 06_report.md | — | Sonnet |

---

*Обновлять этот файл при смене статуса фаз*
