# Контекст для субагентов

## Кто мы
- **Главный агент:** Опездол 🚀 (AI assistant, God Mode)
- **Человек:** Господин (GitHub: kuklevSU10)
- **Workspace:** `C:\Users\kuklev.d.s\clawd`
- **Репозиторий:** github.com/kuklevSU10/clawd-workspace

## Текущий проект
**ВОР Анализ** — создание скилла для автоматической расценки строительных работ.

**Google Sheets таблицы:**
- ID: `1FkMGiiF_ekfkx-AFxe3oZF4pzGYVlYHfKH1cgWnr4hE` (часть 1, 14 листов)
- ID: `12BzbuwShpxEdodX5U_dCHfoU565rZo0bdhRn8eANIyg` (часть 2)
- ID: `1MTxCWB4MhcHZq9zSKgZmjiOHm_vbZfdJtVtT_Wij2Ws` (тренировочный)

**Цель:** Понять структуру ВОР, паттерны накруток, создать скилл для расценки.

## Доступные инструменты
- **Google Workspace MCP:** 128 инструментов (Sheets, Drive, Docs, Gmail, Calendar)
  - Используй: `mcporter call google-workspace.<tool>`
- **GitHub CLI:** `gh` (аккаунт kuklevSU10)
- **Git:** Автокоммит каждый час
- **Скиллы:** automation-workflows, weather, github, mcporter, deep-researcher

## Правила работы
1. **Компактные результаты** — макс 500 слов, сохраняй в файлы
2. **Не грузи большие данные** — макс 100 строк за раз из таблиц
3. **Результат в файл** — не в ответ субагента, а в `projects/<task>/`
4. **Ссылайся, не копируй** — "См. таблицу X, лист Y, строки 5-10"

## Где хранить результаты
- **Анализ ВОР:** `projects/vor-analysis/`
- **Crash анализ:** `projects/crash-analysis/`
- **SQLite кэш:** `projects/sqlite-cache/`
- **Скрипты:** `scripts/`

## Важно
- Ты субагент с чистым контекстом — делай одну задачу качественно
- Вернешь компактный отчет главному агенту
- Господин ценит проактивность и конкретику, не болтовню
