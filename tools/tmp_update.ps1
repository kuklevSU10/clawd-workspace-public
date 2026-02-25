# Clawdbot self-update script
$ErrorActionPreference = "Continue"
Write-Host "[1/4] Saving current version..." -ForegroundColor Cyan
$oldVer = (Get-Content "C:\Users\kuklev.d.s\AppData\Roaming\npm\node_modules\clawdbot\package.json" -Raw | ConvertFrom-Json).version
Write-Host "  Current: $oldVer"

Write-Host "[2/4] Running npm install..." -ForegroundColor Cyan
$env:npm_config_timeout = "120000"
$result = & npm i -g clawdbot@latest 2>&1 | Out-String
Write-Host $result

$newVer = (Get-Content "C:\Users\kuklev.d.s\AppData\Roaming\npm\node_modules\clawdbot\package.json" -Raw | ConvertFrom-Json).version
Write-Host "  New version: $newVer"

if ($newVer -eq $oldVer) {
    Write-Host "[SKIP] Version unchanged ($oldVer). npm registry may not have newer version." -ForegroundColor Yellow
} else {
    Write-Host "[OK] Updated: $oldVer -> $newVer" -ForegroundColor Green
}

Write-Host "[3/4] Running doctor..." -ForegroundColor Cyan
& "C:\Users\kuklev.d.s\AppData\Roaming\npm\clawdbot.cmd" doctor --non-interactive 2>&1 | Out-String | Write-Host

Write-Host "[4/4] Restarting gateway..." -ForegroundColor Cyan
& "C:\Users\kuklev.d.s\AppData\Roaming\npm\clawdbot.cmd" gateway restart 2>&1 | Out-String | Write-Host

Write-Host "[DONE] Update complete." -ForegroundColor Green
