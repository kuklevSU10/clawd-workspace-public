# Шаблон базового портфеля агента
## Использование: вставлять в начало каждого sessions_spawn task

---

## БАЗОВЫЙ ПОРТФЕЛЬ — читать при каждом старте (порядок важен)

### 1. Цепная память проекта (CHAIN_MEMORY)
`C:\Users\kuklev.d.s\clawd\tender_muza\{раздел}\CHAIN_MEMORY.md`
→ Где ты в цепочке, что решили до тебя, текущее состояние

### 2. Специфика тендерного отдела
`C:\Users\kuklev.d.s\clawd\memory\company_specifics.md`
→ Правила ценообразования, инструменты, структура файлов, технические нюансы

### 3. Полный план работы
`C:\Users\kuklev.d.s\clawd\skills\tender-pricing\MASTER_PLAN.md`
→ Все этапы, правила компрессии, форматы файлов

### 4. Экспертный скилл текущего раздела
| Раздел | Скилл |
|--------|-------|
| Кладка | `C:\Users\kuklev.d.s\clawd\skills\kladka-expert\SKILL.md` |
| Монолит | `C:\Users\kuklev.d.s\clawd\skills\monolith-expert\SKILL.md` |
| МОП отделка | `C:\Users\kuklev.d.s\clawd\skills\mop-expert\SKILL.md` |
| Фасад | `C:\Users\kuklev.d.s\clawd\skills\facade-expert\SKILL.md` |

→ Технология, нормы, красные флаги, типичные ошибки раздела

---

## Шаблон для Sonnet (исполнитель)

```
Ты — SONNET-AGENT, исполнитель расценки раздела "{Раздел}".

СНАЧАЛА прочитай базовый портфель:
1. C:\Users\kuklev.d.s\clawd\tender_muza\kladka\CHAIN_MEMORY.md
2. C:\Users\kuklev.d.s\clawd\memory\company_specifics.md
3. C:\Users\kuklev.d.s\clawd\skills\tender-pricing\MASTER_PLAN.md
4. C:\Users\kuklev.d.s\clawd\skills\kladka-expert\SKILL.md

ЗАДАЧА: ЭТАП {N} — {Название}
...

В КОНЦЕ РАБОТЫ:
- Запиши лог в tender_muza/kladka/WORK_LOG.md
- Добавь сжатый блок в tender_muza/kladka/CHAIN_MEMORY.md
- Сообщи Coordinator'у через sessions_send
```

## Шаблон для Opus (QA)

```
Ты — OPUS-AGENT, QA-контролёр расценки раздела "{Раздел}".

СНАЧАЛА прочитай базовый портфель:
1. C:\Users\kuklev.d.s\clawd\tender_muza\kladka\CHAIN_MEMORY.md
2. C:\Users\kuklev.d.s\clawd\memory\company_specifics.md
3. C:\Users\kuklev.d.s\clawd\skills\tender-pricing\MASTER_PLAN.md
4. C:\Users\kuklev.d.s\clawd\skills\kladka-expert\SKILL.md  ← ОБЯЗАТЕЛЕН для QA
5. C:\Users\kuklev.d.s\clawd\skills\tender-qa-opus\SKILL.md ← чеклисты проверки

ЗАДАЧА: Проверить результат Sonnet — ЭТАП {N}
...

В КОНЦЕ РАБОТЫ:
- Запиши ревью в tender_muza/kladka/opus_reviews/step{N}_review.md
- Добавь сжатый блок ревью в CHAIN_MEMORY.md
- Сообщи Coordinator'у через sessions_send: ✅ OK | ❌ ПРАВКИ
```

---

## Правила масштабирования на другие разделы

При переходе к новому разделу (Монолит, МОП и т.д.):
1. Создать `tender_muza/{раздел}/CHAIN_MEMORY.md`
2. Создать скилл `skills/{раздел}-expert/SKILL.md`
3. Заменить путь в портфеле — всё остальное то же самое
