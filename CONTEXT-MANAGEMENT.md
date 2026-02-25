# CONTEXT-MANAGEMENT.md — Полная схема управления контекстом

**Последнее обновление:** 2026-02-17

---

## ВСТРОЕННЫЕ МЕХАНИЗМЫ CLAWDBOT

### 1. Auto-Compaction (автоматическое сжатие)
**Что:** Когда контекст близок к лимиту → старые сообщения сжимаются в summary.

**Настройки:**
```json5
agents.defaults.compaction: {
  reserveTokensFloor: 20000,  // запас перед compaction
  memoryFlush: {
    enabled: true,            // писать в память перед сжатием
    softThresholdTokens: 4000
  }
}
```

**Команды:**
- `/compact` — ручное сжатие (с инструкцией: `/compact Focus on decisions`)
- `/status` — показывает 🧹 Compactions: N

### 2. Memory Flush (автозапись перед сжатием)
**Что:** Перед compaction агент автоматически пишет важное в `memory/YYYY-MM-DD.md`.

**Как работает:** Silent turn с `NO_REPLY` — пользователь не видит.

### 3. Session Pruning (очистка tool results)
**Что:** Старые результаты exec/read удаляются из контекста (не из истории).

**Настройки:**
```json5
agents.defaults.contextPruning: {
  mode: "cache-ttl",
  ttl: "5m",
  keepLastAssistants: 3,
  hardClear: { enabled: true }
}
```

### 4. Memory Search (семантический поиск)
**Что:** Векторный поиск по `MEMORY.md` + `memory/*.md` без загрузки файлов.

**Инструменты:**
- `memory_search` — найти релевантные куски (возвращает snippets)
- `memory_get` — читать конкретные строки после поиска

**Настройки:**
```json5
agents.defaults.memorySearch: {
  provider: "openai",         // или "gemini", "local"
  model: "text-embedding-3-small",
  cache: { enabled: true }    // кэш embeddings
}
```

### 5. Workspace Injection (автоматическая загрузка)
**Файлы всегда в контексте:**
- `AGENTS.md`, `SOUL.md`, `USER.md`, `IDENTITY.md`
- `TOOLS.md`, `HEARTBEAT.md`, `BOOTSTRAP.md`

**Лимит на файл:** 20,000 chars (truncation если больше)

---

## ИНСПЕКЦИЯ КОНТЕКСТА

```
/status              — краткий статус (токены, сессия)
/context list        — что загружено + размеры
/context detail      — детально по tools и skills
/usage tokens        — добавить footer с токенами к ответам
```

---

## КЭШ-МЕНЕДЖМЕНТ

### Что есть в Clawdbot:
1. **Embedding cache** — кэширует embeddings для memory search
2. **Anthropic prompt cache** — автоматически для повторяющихся промптов

### Что делаем сами для ВОР/тендеров:

#### DuckDB как кэш данных
```
tools/prices.duckdb     — база цен АВР (28K записей)
tools/avr_embs.npz      — embeddings названий работ
tools/vor_embs.npz      — embeddings позиций ВОР
```

**Почему:** SQL-запросы вместо загрузки всей таблицы в контекст.

#### SQLite для больших таблиц
```
tools/excel-to-sqlite/  — импорт Excel → SQLite
```

**Почему:** Работа с миллионами строк без OOM.

---

## ПРАВИЛА ДЛЯ АГЕНТА (Опездол)

### DO (делать):
1. **memory_search первый** — перед любым вопросом о прошлом
2. **SQL вместо загрузки** — `SELECT * FROM x LIMIT 10` вместо чтения файла
3. **Ссылки вместо копий** — "см. agents/masonry_norms.md строки 50-80"
4. **Частичное чтение** — `Read(path, offset=50, limit=30)`
5. **Делегировать** — `sessions_spawn` для анализа данных
6. **Резюмировать** — после получения данных, сжать ответ

### DON'T (не делать):
1. ❌ Загружать целые Excel/CSV в контекст
2. ❌ Копировать содержимое файлов в ответы
3. ❌ Держать tool results "на всякий случай"
4. ❌ Игнорировать предупреждения о размере контекста

### Пороги:
- **100K токенов:** Архивировать диалог, предупредить
- **150K токенов:** СТОП. Чекпоинт. Не продолжать сложные задачи.
- **180K токенов:** Критично. `/compact` немедленно.

---

## АРХИТЕКТУРА ДАННЫХ

```
                    ┌─────────────────┐
                    │   Контекст LLM  │
                    │   (200K limit)  │
                    └────────┬────────┘
                             │
           ┌─────────────────┼─────────────────┐
           │                 │                 │
    ┌──────▼──────┐   ┌──────▼──────┐   ┌──────▼──────┐
    │  Workspace  │   │   Memory    │   │   Skills    │
    │  Injection  │   │   Search    │   │  On-Demand  │
    │  (auto)     │   │  (semantic) │   │   (read)    │
    └──────┬──────┘   └──────┬──────┘   └──────┬──────┘
           │                 │                 │
    ┌──────▼──────┐   ┌──────▼──────┐   ┌──────▼──────┐
    │ AGENTS.md   │   │ MEMORY.md   │   │ SKILL.md    │
    │ SOUL.md     │   │ memory/*.md │   │ (per skill) │
    │ TOOLS.md    │   │ sessions*   │   │             │
    │ USER.md     │   │ (opt-in)    │   │             │
    │ HEARTBEAT.md│   │             │   │             │
    └─────────────┘   └─────────────┘   └─────────────┘

                             │
                    ┌────────▼────────┐
                    │   DATA LAYER    │
                    │   (SQL/Files)   │
                    └────────┬────────┘
                             │
           ┌─────────────────┼─────────────────┐
           │                 │                 │
    ┌──────▼──────┐   ┌──────▼──────┐   ┌──────▼──────┐
    │  DuckDB     │   │  SQLite     │   │  Embeddings │
    │  prices.db  │   │  (imports)  │   │  *.npz      │
    └─────────────┘   └─────────────┘   └─────────────┘
```

---

## КОМАНДЫ ДЛЯ ПРОВЕРКИ

```bash
# Статус контекста
/status

# Детальный breakdown
/context detail

# Ручное сжатие
/compact Keep decisions and open questions

# Новая сессия (сброс истории)
/new
```

---

## ЧЕКЛИСТ ПЕРЕД БОЛЬШОЙ ЗАДАЧЕЙ

- [ ] Проверить `/status` — сколько токенов?
- [ ] Если >100K — `/compact` сначала
- [ ] Данные через SQL, не загрузкой
- [ ] Анализ делегировать субагенту
- [ ] Результат — резюме, не raw data

---

*Документ: CONTEXT-MANAGEMENT.md*
*Автор: Опездол*
*На основе: docs.clawd.bot*
