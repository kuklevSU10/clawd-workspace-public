# OpenClaw Full Fix Report (2026-02-24)

## Goal
Stabilize OpenClaw on Windows so Telegram/Discord agent replies consistently and service auto-recovers without popup windows.

## Root Causes Found
1. Mixed runtime state (CLI updated, but old gateway process still running).
2. Broken/fragile watchdog script (`superwatch.ps1`) with malformed line in node process check.
3. Background cron watchdog (`agent-watchdog` every 5 min) creating extra model load/noise.
4. Auth profile drift risk (switching to non-working Anthropic profile could lead to 401).
5. Historical port conflicts from repeated manual restarts (`Port 18789 is already in use`).

## Changes Applied
1. Updated OpenClaw package globally:
   - `npm -g install openclaw@latest`
   - Installed version now: `2026.2.23`.
2. Backups created before changes:
   - `C:\Users\kuklev.d.s\.openclaw\backups\hardening-20260224-191420`
3. Fixed watchdog:
   - File: `C:\Users\kuklev.d.s\.openclaw\superwatch.ps1`
   - Rewrote script to valid PowerShell, removed malformed line, reduced aggressiveness:
     - check interval: 30s
     - cooldown between restart attempts: 120s
4. Locked Anthropic auth order to working profile:
   - `openclaw models auth order set --agent main --provider anthropic anthropic:claude-cli`
5. Disabled noisy cron watchdog job:
   - disabled job id `09af6923-0013-48fa-8bd1-4da70a5ec3b3` (`agent-watchdog`)
6. Updated launcher metadata to current version:
   - `C:\Users\kuklev.d.s\.openclaw\gateway.cmd`
   - `C:\Users\kuklev.d.s\.openclaw\node.cmd`
   - `OPENCLAW_SERVICE_VERSION=2026.2.23`
7. Performed clean restart cycle for tasks and openclaw node/gateway processes.

## Current State (after fixes)
- `openclaw --version` => `2026.2.23`
- Health checks repeated multiple times:
  - Telegram: `ok`
  - Discord: `ok`
- Telegram smoke tests completed successfully (`OK` reply from agent).
- Single active gateway/node host pair confirmed.

## Important Notes
- `openclaw status` may still display `app 2026.2.22-2` in Overview due service/runtime metadata caching in this build path, but running package is updated and smoke tests pass.
- Some `Discord 1006/1000` reconnects are normal transient websocket behavior and were auto-recovered during tests.

## Recommended Daily Checks
1. `C:\Users\kuklev.d.s\AppData\Roaming\npm\openclaw.cmd health`
2. `C:\Users\kuklev.d.s\AppData\Roaming\npm\openclaw.cmd logs --follow`
3. `C:\Users\kuklev.d.s\AppData\Roaming\npm\openclaw.cmd status`

## Safe Recovery Procedure (if Telegram goes silent)
1. `schtasks /End /TN "OpenClaw Superwatch"`
2. `schtasks /End /TN "OpenClaw Node"`
3. `schtasks /End /TN "OpenClaw Gateway"`
4. Start back in order:
   - `schtasks /Run /TN "OpenClaw Gateway"`
   - `schtasks /Run /TN "OpenClaw Node"`
   - `schtasks /Run /TN "OpenClaw Superwatch"`
5. Verify:
   - `openclaw health`

## Files Touched
- `C:\Users\kuklev.d.s\.openclaw\superwatch.ps1`
- `C:\Users\kuklev.d.s\.openclaw\gateway.cmd`
- `C:\Users\kuklev.d.s\.openclaw\node.cmd`
- `C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\OPENCLAW_FULL_FIX_2026-02-24.md`
