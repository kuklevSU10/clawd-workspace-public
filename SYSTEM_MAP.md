# SYSTEM MAP — Полная карта инструментов и связей

*Обновлено: 2026-02-19*

## Архитектура агентов

```
                        ГОСПОДИН
                           |
                     COORDINATOR (я)
                      main session
                    model: sonnet/opus
                           |
        ┌──────────┬───────┼───────┬──────────┐
        ▼          ▼       ▼       ▼          ▼
   SONNET-1    SONNET-2  SONNET-N  OPUS-QA  OPUS-RESEARCH
   Исполнитель Исполнитель ...     Контроль  Аналитика
```

## 1. ИНФРАСТРУКТУРА (ops layer)

| Инструмент | Файл | Что делает | Кто использует |
|---|---|---|---|
| ops.py | `tools/ops.py` | Чекпоинты, cron логи, agent логи | Coordinator + субагенты |
| ops.db | `data/ops.db` | SQLite: 4 таблицы | ops.py |
| git_autocommit | `tools/git_autocommit.py` | Git add + commit + push + ops лог | Cron каждый час |
| Шаблоны | `templates/*.md` | 5 шаблонов для spawn | Coordinator |

**Статус: РАБОТАЕТ**

## 2. ТЕНДЕРНАЯ РАСЦЕНКА (tender layer)

### Скиллы-эксперты (Sonnet-агенты):

| Скилл | SKILL.md | Энциклопедия | Строк | Статус |
|---|---|---|---|---|
| kladka-expert | ✅ | ENCYCLOPEDIA_FINAL.md | 110KB | Полный |
| monolit-expert | ❌ | ENCYCLOPEDIA_MONOLIT.md + ADDON | 81KB | Нет SKILL.md |
| krovlya-expert | ❌ | ENCYCLOPEDIA_KROVLYA.md + ADDON | 75KB | Нет SKILL.md |
| fasad-expert | ❌ | ENCYCLOPEDIA_FASAD.md + ADDON | 72KB | Нет SKILL.md |
| ovik-expert | ❌ | ENCYCLOPEDIA_OVIK.md + ADDON | 71KB | Нет SKILL.md |
| electro-expert | ❌ | ENCYCLOPEDIA_ELECTRO.md + ADDON | 65KB | Нет SKILL.md |

### Скиллы координации:

| Скилл | Что делает | Статус |
|---|---|---|
| tender-pricing | Архитектура Sonnet→Opus | ✅ Готов |
| tender-qa-opus | QA ревью от Opus | ✅ Готов |
| tender-department | 3 автономных агента на FastAPI | ⚠️ Сервер не запущен |
| excel-expert | Энциклопедия Примавера К14 | ✅ 782 строки |

### Данные тендера (tenders/muza_etap1/kladka/):

| Файл | Что | Формат | В SQL? |
|---|---|---|---|
| 01_vor_raw.json | Сырые позиции ВОР | JSON | ❌ |
| 02_vor_enriched.json | Обогащённый ВОР | JSON | ❌ |
| 03_context_kladka.md | Контекст NB (116KB) | MD | Не нужно |
| 04_pricing_results.json | Результаты расценки | JSON | ❌ |
| opus_reviews/*.md | Ревью Opus | MD | Не нужно |
| WORK_LOG.md | Лог работы | MD | Не нужно |
| CHAIN_MEMORY.md | Память цепочки | MD | Не нужно |

## 3. ЦЕНОВАЯ БАЗА (price layer)

| Инструмент | Файл | Что | Размер | Формат |
|---|---|---|---|---|
| AVR справочник | `tools/calc_db.json` | 3225 расценок | 4.5MB | JSON |
| Цены | `tools/price_db.json` | Справочник цен | 446KB | JSON |
| DuckDB цены | `tools/prices.duckdb` | Ценовая БД | 5.5MB | DuckDB |
| ВОР позиции | `tools/vor_positions.json` | Все позиции ВОР | 1.2MB | JSON |
| Матчинг | `tools/matching_results.json` | Результат сопоставления | 19MB | JSON |
| AVR имена | `tools/avr_names.json` | Справочник имён AVR | 300KB | JSON |

### Векторные индексы (embeddings):

| Файл | Размер | Что |
|---|---|---|
| vor_embs.npz | 43MB | Эмбеддинги позиций ВОР |
| calc_db_embs.npz | 39MB | Эмбеддинги расценок AVR |
| avr_embs.npz | 24MB | Эмбеддинги AVR |
| embeddings_cache.npz | 16MB | Кэш эмбеддингов |

## 4. ВНЕШНИЕ ИНТЕГРАЦИИ

| Инструмент | Статус | Доступ |
|---|---|---|
| NotebookLM | ✅ Работает | clawd browser (CDP :18800) |
| Google Sheets/Drive/Docs | ✅ MCP | OAuth авторизован |
| Gmail | ✅ MCP | OAuth |
| Google Calendar | ✅ MCP | OAuth |
| GitHub (kuklevSU10) | ✅ MCP + gh CLI | PAT токен |
| Excel→SQLite | ✅ Toolkit | `tools/excel-to-sqlite/` |
| DuckDB | ✅ | `tools/prices.duckdb` |
| Weather (wttr.in) | ✅ | curl |

## 5. УТИЛИТЫ

| Скилл | Что | Статус |
|---|---|---|
| deep-researcher | Многораундовый deep research | ✅ |
| find-skills | Поиск скиллов на ClawdHub | ✅ |
| self-improving-agent | Самообучение на ошибках | ✅ |
| automation-workflows | Автоматизация (Zapier/Make/n8n) | ✅ |
| weather | Погода | ✅ |
| gifgrep | Поиск гифок | ✅ |

---

## ПРОБЛЕМЫ (что сломано / не связано)

### КРИТИЧЕСКИЕ:

1. **5 экспертов без SKILL.md** — monolit, krovlya, fasad, ovik, electro
   - Энциклопедии есть, но нет инструкций для агента
   - Coordinator не может спавнить их как рабочих — нет описания задачи
   - **Нужно:** создать SKILL.md для каждого по образцу kladka-expert

2. **Ценовые данные не в SQL** — 4.5MB JSON + 19MB матчинг загружаются целиком в память
   - calc_db.json (3225 расценок) — должно быть в SQLite
   - matching_results.json (19MB) — должно быть в SQLite
   - **Нужно:** `data/tender.db` с таблицами positions, prices, matches

3. **tender-department не работает** — требует FastAPI сервер на :8100 + прокси :8082
   - Сервер не запущен, агенты не активны
   - **Нужно:** решить — нужен ли вообще? или заменить на spawn-based?

### СРЕДНИЕ:

4. **Энциклопедии раздроблены** — основной файл + ADDON отдельно
   - Нужно мержить ADDON в основной при следующем обогащении

5. **vor_validator не интегрирован с ops.py**
   - `tools/vor_validator/` работает отдельно, не логирует в ops.db

6. **Скрипты в scripts/ забыты:**
   - `claude-watcher.ps1` — мониторинг Claude (используется?)
   - `sync-sheets-to-sqlite.js` — синхронизация Sheets (используется?)
   - `update-subagents-status.js` — обновление статуса (используется?)

### НИЗКИЕ:

7. **~100 tmp_*.py файлов в tools/** — мусор от прошлых задач
8. **Дублированные данные** — vor_positions.json в tools/ И в vor_validator/cache/
