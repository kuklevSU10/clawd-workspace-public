# Claude Code Watcher
# Следит за процессом brisk-nexus и отправляет уведомления в Telegram

$sessionId = "brisk-nexus"
$telegramBotToken = "8593751550:AAE6oxx85UThfuL74UQeKHEsui-65R529Ng"
$telegramChatId = "1843383437"

function Send-TelegramMessage {
    param([string]$message)
    
    $url = "https://api.telegram.org/bot$telegramBotToken/sendMessage"
    $body = @{
        chat_id = $telegramChatId
        text = $message
        parse_mode = "Markdown"
    } | ConvertTo-Json
    
    try {
        Invoke-RestMethod -Uri $url -Method Post -Body $body -ContentType "application/json"
    } catch {
        Write-Host "Failed to send Telegram message: $_"
    }
}

# Проверяем каждую минуту
while ($true) {
    # Получаем последние 50 строк лога
    $log = clawdbot process log --sessionId $sessionId --limit 50 2>&1
    
    # Ищем вопросы от Claude
    if ($log -match "Do you want to proceed\?") {
        Send-TelegramMessage "🤖 **Claude Code спрашивает разрешение**`n`n$log"
    }
    
    # Проверяем завершился ли процесс
    $status = clawdbot process poll --sessionId $sessionId 2>&1
    if ($status -match "not found" -or $status -match "completed") {
        Send-TelegramMessage "✅ **Claude Code завершил работу**`n`nПроцесс: $sessionId"
        break
    }
    
    Start-Sleep -Seconds 60
}
