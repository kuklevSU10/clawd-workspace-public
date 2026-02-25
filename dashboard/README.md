# Dashboard субагентов

## Быстрый старт

1. **Запустить обновление данных:**
```bash
node scripts/update-subagents-status.js
```

2. **Открыть dashboard:**
```bash
# В браузере откройте:
file:///C:/Users/kuklev.d.s/clawd/dashboard/subagents-monitor.html
```

3. **Автообновление (опционально):**
```bash
# Windows - каждую секунду
while ($true) { node scripts/update-subagents-status.js; Start-Sleep -Seconds 1 }

# Или создать cron job (рекомендуется)
clawdbot cron add --text "Обновить status.json субагентов" --schedule "* * * * * *"
```

## Альтернатива: Через Canvas

Если хочешь видеть dashboard прямо в Telegram/интерфейсе Clawdbot:

```bash
# Опездол может показать canvas с live updates
canvas present dashboard/subagents-monitor.html
```

## Что показывает

- **Всего субагентов** - количество запущенных
- **Активных** - сколько сейчас работают
- **Для каждого субагента:**
  - Label (имя задачи)
  - Статус (running/timeout/done)
  - Задача (что делает)
  - Токены использовано
  - Количество сообщений
  - Время последнего обновления

## Обновление

Dashboard автоматически обновляется каждую секунду, читая `status.json`.
