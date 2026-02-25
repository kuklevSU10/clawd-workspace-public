# Rollback: openclaw -> clawdbot
# Запуск: powershell -ExecutionPolicy Bypass -File "C:\Users\kuklev.d.s\clawd\tools\rollback_to_clawdbot.ps1"

Write-Host "[1/6] Stopping openclaw PM2 processes..."
pm2 stop openclaw-gateway 2>$null
pm2 delete openclaw-gateway 2>$null

Write-Host "[2/6] Removing OpenClaw scheduled tasks..."
Unregister-ScheduledTask -TaskName "OpenClaw Gateway" -Confirm:$false -ErrorAction SilentlyContinue
Unregister-ScheduledTask -TaskName "OpenClaw Node" -Confirm:$false -ErrorAction SilentlyContinue

Write-Host "[3/6] Starting clawdbot-gateway via PM2..."
pm2 start "C:\Users\kuklev.d.s\AppData\Roaming\npm\node_modules\clawdbot\dist\entry.js" `
  --name "clawdbot-gateway" `
  --interpreter "C:\Program Files\nodejs\node.exe" `
  -- gateway --port 18789
pm2 save

Write-Host "[4/6] Restoring Clawdbot scheduled tasks..."
$trigger  = New-ScheduledTaskTrigger -AtLogOn
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Minutes 0)

# Gateway (PM2 resurrect)
$a1 = New-ScheduledTaskAction `
  -Execute "C:\Users\kuklev.d.s\AppData\Roaming\npm\pm2.cmd" `
  -Argument "resurrect"
Register-ScheduledTask -TaskName "Clawdbot Gateway" -Action $a1 `
  -Trigger $trigger -Settings $settings -RunLevel Highest -Force

# Node Host
$a2 = New-ScheduledTaskAction `
  -Execute "C:\Users\kuklev.d.s\.clawdbot\node.cmd"
Register-ScheduledTask -TaskName "Clawdbot Node" -Action $a2 `
  -Trigger $trigger -Settings $settings -RunLevel Highest -Force

Write-Host "[5/6] Starting Clawdbot Node Host..."
Start-Process -FilePath "C:\Users\kuklev.d.s\.clawdbot\node.cmd" -WindowStyle Hidden

Write-Host "[6/6] Checking status..."
Start-Sleep -Seconds 3
clawdbot health

Write-Host ""
Write-Host "Rollback complete. Clawdbot is running."
