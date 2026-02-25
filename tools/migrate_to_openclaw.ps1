# Migration: clawdbot -> openclaw
# Run: powershell -ExecutionPolicy Bypass -File "C:\Users\kuklev.d.s\clawd\tools\migrate_to_openclaw.ps1"
# Rollback: powershell -ExecutionPolicy Bypass -File "C:\Users\kuklev.d.s\clawd\tools\rollback_to_clawdbot.ps1"

$ErrorActionPreference = "Stop"
if (Get-Variable PSNativeCommandUseErrorActionPreference -ErrorAction SilentlyContinue) {
    $PSNativeCommandUseErrorActionPreference = $false
}

$NODE    = "C:\Program Files\nodejs\node.exe"
$NPM_BIN = "C:\Users\kuklev.d.s\AppData\Roaming\npm"
$PM2_CMD = "$NPM_BIN\pm2.cmd"
$OC_CMD  = "$NPM_BIN\openclaw.cmd"
$OC_MJS  = "$NPM_BIN\node_modules\openclaw\openclaw.mjs"
$OC_JS   = "$NPM_BIN\node_modules\openclaw\dist\entry.js"
$OC_DIR  = "C:\Users\kuklev.d.s\.openclaw"
$CB_DIR  = "C:\Users\kuklev.d.s\.clawdbot"

function Step($n, $msg) { Write-Host ""; Write-Host "[$n] $msg" -ForegroundColor Cyan }
function OK($msg)        { Write-Host "    OK: $msg" -ForegroundColor Green }
function FAIL($msg)      { Write-Host "    FAIL: $msg" -ForegroundColor Red; exit 1 }
function WARN($msg)      { Write-Host "    WARN: $msg" -ForegroundColor Yellow }

$script:OC_ENTRY = $null
$script:OC_PM2_ENTRY = $null
$script:OC_MODE = $null

if (Test-Path $OC_CMD) {
    $script:OC_ENTRY = $OC_CMD
    $script:OC_MODE = "cmd"
} elseif (Test-Path $OC_MJS) {
    $script:OC_ENTRY = $OC_MJS
    $script:OC_MODE = "node"
} elseif (Test-Path $OC_JS) {
    $script:OC_ENTRY = $OC_JS
    $script:OC_MODE = "node"
} else {
    FAIL "openclaw entrypoint not found. Run: npm i -g openclaw@latest"
}

if (Test-Path $OC_MJS) {
    $script:OC_PM2_ENTRY = $OC_MJS
} elseif (Test-Path $OC_JS) {
    $script:OC_PM2_ENTRY = $OC_JS
} else {
    FAIL "openclaw runtime entrypoint not found. Expected one of: $OC_MJS or $OC_JS"
}

function Invoke-OpenClaw {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Args)
    if ($script:OC_MODE -eq "cmd") {
        & $script:OC_ENTRY @Args
    } else {
        & $script:NODE $script:OC_ENTRY @Args
    }
}

if (-not (Test-Path $PM2_CMD)) {
    FAIL "pm2.cmd not found: $PM2_CMD"
}

function Invoke-PM2 {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Args)
    & $script:PM2_CMD @Args
}

# ============================================================
Step "0/9" "Check openclaw is healthy"
# ============================================================

$verOut  = Invoke-OpenClaw @("--version") 2>&1
$errLines = $verOut | Where-Object { $_ -match "escapes package directory" }
if ($errLines) { FAIL "openclaw packaging bug still present. Wait for patch and re-run." }

$verStr = ($verOut | Where-Object { $_ -match "\d{4}" } | Select-Object -First 1).ToString().Trim()
OK "openclaw $verStr -- clean"

# ============================================================
Step "1/9" "Backup configs"
# ============================================================

$date  = Get-Date -Format "yyyyMMdd-HHmm"
$cbBak = "$env:USERPROFILE\.clawdbot-backup-$date"
$ocBak = "$env:USERPROFILE\.openclaw-backup-$date"

Copy-Item $CB_DIR $cbBak -Recurse -Force
Copy-Item $OC_DIR $ocBak -Recurse -Force
OK "Backup: $cbBak"
OK "Backup: $ocBak"

# ============================================================
Step "2/9" "Validate openclaw.json"
# ============================================================

$cfgPath = "$OC_DIR\openclaw.json"
if (-not (Test-Path $cfgPath)) { FAIL "openclaw.json not found: $cfgPath" }

$cfg = Get-Content $cfgPath -Raw | ConvertFrom-Json
if ($cfg.gateway.mode -ne "local")       { FAIL "gateway.mode must be 'local', got '$($cfg.gateway.mode)'" }
if (-not $cfg.channels.telegram.botToken) { FAIL "channels.telegram.botToken missing" }
if (-not $cfg.channels.discord.token)     { FAIL "channels.discord.token missing" }

OK "openclaw.json valid (gateway=local, telegram OK, discord OK)"

# Normalize Anthropic transport for Claude OAuth compatibility.
$cfgChanged = $false
if ($cfg.models -and $cfg.models.providers -and $cfg.models.providers.anthropic) {
    if ($cfg.models.providers.anthropic.api -ne "anthropic-messages") {
        $cfg.models.providers.anthropic.api = "anthropic-messages"
        $cfgChanged = $true
    }
    if ($cfg.models.providers.anthropic.baseUrl -ne "https://api.anthropic.com") {
        $cfg.models.providers.anthropic.baseUrl = "https://api.anthropic.com"
        $cfgChanged = $true
    }
}
if ($cfgChanged) {
    $cfg | ConvertTo-Json -Depth 100 | Set-Content -Path $cfgPath -Encoding UTF8
    WARN "Normalized Anthropic provider transport in openclaw.json (api=anthropic-messages)"
}

$agentModelsPath = "$OC_DIR\agents\main\agent\models.json"
if (Test-Path $agentModelsPath) {
    $agentModels = Get-Content -Raw $agentModelsPath | ConvertFrom-Json
    $agentChanged = $false
    if ($agentModels.providers -and $agentModels.providers.anthropic) {
        if ($agentModels.providers.anthropic.api -ne "anthropic-messages") {
            $agentModels.providers.anthropic.api = "anthropic-messages"
            $agentChanged = $true
        }
        if ($agentModels.providers.anthropic.baseUrl -ne "https://api.anthropic.com") {
            $agentModels.providers.anthropic.baseUrl = "https://api.anthropic.com"
            $agentChanged = $true
        }
    }
    if ($agentChanged) {
        $agentModels | ConvertTo-Json -Depth 100 | Set-Content -Path $agentModelsPath -Encoding UTF8
        WARN "Normalized Anthropic provider transport in agent models.json"
    }
}

# ============================================================
Step "3/9" "Stop clawdbot -- downtime starts"
# ============================================================

$prevErr = $ErrorActionPreference
$ErrorActionPreference = "Continue"
try {
    cmd /c "`"$PM2_CMD`" stop clawdbot-gateway" *> $null
    cmd /c "`"$PM2_CMD`" delete clawdbot-gateway" *> $null
    cmd /c "`"$PM2_CMD`" save --force" *> $null
} finally {
    $ErrorActionPreference = $prevErr
}
OK "PM2: clawdbot-gateway removed"

Disable-ScheduledTask -TaskName "Clawdbot Gateway"    -ErrorAction SilentlyContinue
Disable-ScheduledTask -TaskName "Clawdbot Node"       -ErrorAction SilentlyContinue
Disable-ScheduledTask -TaskName "Clawdbot Superwatch" -ErrorAction SilentlyContinue
OK "Task Scheduler: Clawdbot tasks disabled"

Start-Sleep -Seconds 3

# ============================================================
Step "4/9" "Start openclaw-gateway via PM2"
# ============================================================

cmd /c "`"$PM2_CMD`" start `"$script:OC_PM2_ENTRY`" --name openclaw-gateway --interpreter `"$NODE`" -- gateway --port 18789" | Out-Null

Start-Sleep -Seconds 6

$pidRaw = (cmd /c "`"$PM2_CMD`" pid openclaw-gateway" 2>&1 | Select-Object -First 1).ToString().Trim()
$gwPid = 0
[void][int]::TryParse($pidRaw, [ref]$gwPid)
if ($gwPid -le 0) {
    Invoke-PM2 logs openclaw-gateway --lines 30 --nostream 2>&1 | Write-Host
    FAIL "openclaw-gateway did not start. See logs above."
}

Invoke-PM2 save
OK "PM2: openclaw-gateway online (PID=$gwPid)"

# ============================================================
Step "5/9" "Create openclaw node.cmd"
# ============================================================

$nodeCmdPath = "$OC_DIR\node.cmd"
$nodeCmdContent = "@echo off`r`nrem OpenClaw Node Host`r`n`"$NODE`" `"$script:OC_PM2_ENTRY`" node run --host 127.0.0.1 --port 18789 --display-name PC-119022`r`n"
[System.IO.File]::WriteAllText($nodeCmdPath, $nodeCmdContent, [System.Text.Encoding]::ASCII)
OK "node.cmd: $nodeCmdPath"

# ============================================================
Step "6/9" "Create Task Scheduler tasks for OpenClaw"
# ============================================================

$trigger  = New-ScheduledTaskTrigger -AtLogOn
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Minutes 0)

$a1 = New-ScheduledTaskAction -Execute "$NPM_BIN\pm2.cmd" -Argument "resurrect"
Register-ScheduledTask -TaskName "OpenClaw Gateway" -Action $a1 `
    -Trigger $trigger -Settings $settings -RunLevel Highest -Force | Out-Null
OK "Task Scheduler: OpenClaw Gateway"

$a2 = New-ScheduledTaskAction -Execute $nodeCmdPath
Register-ScheduledTask -TaskName "OpenClaw Node" -Action $a2 `
    -Trigger $trigger -Settings $settings -RunLevel Highest -Force | Out-Null
OK "Task Scheduler: OpenClaw Node"

# ============================================================
Step "7/9" "Start Node Host"
# ============================================================

Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"$nodeCmdPath`"" -WindowStyle Hidden
Start-Sleep -Seconds 2
OK "Node Host started"

# ============================================================
Step "8/9" "Update PM2 startup"
# ============================================================

Invoke-PM2 save
OK "PM2 dump saved -- pm2-windows-startup will resurrect on reboot"

# ============================================================
Step "9/9" "Smoke test"
# ============================================================

Start-Sleep -Seconds 5
$health = Invoke-OpenClaw @("health") 2>&1

if (($health -join "`n") -match "pairing required") {
    WARN "Gateway requested pairing. Approving latest pending device and retrying health..."
    Invoke-OpenClaw @("devices", "approve", "--latest") 2>&1 | Out-Null
    Start-Sleep -Seconds 2
    $health = Invoke-OpenClaw @("health") 2>&1
}

Write-Host ($health -join "`n")

$tgOk = $health | Where-Object { $_ -match "telegram.*ok" }
$dcOk = $health | Where-Object { $_ -match "discord.*ok"  }

if (-not $tgOk) { WARN "Telegram not OK -- check botToken in openclaw.json" }
if (-not $dcOk) { WARN "Discord not OK -- check token in openclaw.json" }

Write-Host ""
if ($tgOk -and $dcOk) {
    Write-Host "============================================================" -ForegroundColor Green
    Write-Host "  MIGRATION COMPLETE. openclaw is running." -ForegroundColor Green
    Write-Host "  Telegram: OK  |  Discord: OK" -ForegroundColor Green
    Write-Host "  Rollback: powershell -ExecutionPolicy Bypass -File C:\Users\kuklev.d.s\clawd\tools\rollback_to_clawdbot.ps1" -ForegroundColor Yellow
    Write-Host "============================================================" -ForegroundColor Green
} else {
    Write-Host "============================================================" -ForegroundColor Yellow
    Write-Host "  Migration done, but check channels above." -ForegroundColor Yellow
    Write-Host "  Debug: pm2 logs openclaw-gateway" -ForegroundColor Yellow
    Write-Host "============================================================" -ForegroundColor Yellow
}
