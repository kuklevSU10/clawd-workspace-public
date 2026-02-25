# ERRORS.md — Журнал ошибок

---

## [ERR-20260219-001] subagent-file-write

**Logged**: 2026-02-19T11:00:00+03:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
Субагенты генерируют контент в голове, затем делают один гигантский `edit` — JSON обрезается, файл не записывается.

### Error
```
stopReason: "terminated"
output: 8 tokens (почти ноль — edit не выполнился)
Файл остался неизменным после 9 минут работы агента
```

### Context
- Субагенты enrich-monolit, enrich-krovlya, enrich-fasad, enrich-ovik, enrich-electro
- Задача: расширить энциклопедии на 400-500 строк
- Паттерн: агент думал долго → пытался edit(oldText=4 строки, newText=500 строк) → JSON обрывался

### Suggested Fix
Писать инкрементально: раздел → Write() → следующий раздел → Write() → Python append

### Resolution
- **Resolved**: 2026-02-19T11:30:00+03:00
- **Notes**: Добавлено правило в AGENTS.md. Создан шаблон `templates/subagent-task-template.md`
- **Status**: promoted — правило в AGENTS.md

---

## [ERR-20260219-002] web-search-401-subagents

**Logged**: 2026-02-19T11:00:00+03:00
**Priority**: high
**Status**: pending
**Area**: config

### Summary
web_search возвращает 401 в субагентах ("User not found"). В главной сессии иногда работает.

### Error
```
Perplexity API error (401): {"error":{"message":"User not found.","code":401}}
```

### Context
- OpenRouter API key прописан в clawdbot.json через config.patch
- env.vars.OPENROUTER_API_KEY = "sk-or-v1-..."
- Субагенты не могут вызвать web_search
- Модель переключена на perplexity/sonar (было sonar-pro) — НЕ проверено работает ли

### Resolution
- **Resolved**: 2026-02-19T12:00:00+03:00
- **Fix**: Переключили модель с `perplexity/sonar-pro` на `perplexity/sonar` в config.patch
- **Verified**: тестовый субагент получил данные (цена бетон М300 Москва 2025)
- **Status**: resolved

---
