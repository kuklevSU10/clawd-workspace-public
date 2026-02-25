# Agent Watchdog System

## Purpose
Fully autonomous crash recovery for all agents.

## Components
1. **watchdog cron** — every 5 min, checks sub-agents via sessions_list
2. **boot-recovery** — on main session start, read ops.py status + recover
3. **resilient-spawn template** — every sub-agent saves checkpoints + can be restarted

## Watchdog Logic (cron text)
1. sessions_list(activeMinutes=60, messageLimit=1)
2. For each agent with abortedLastRun=true:
   - Read ops.py checkpoint for that project
   - Spawn new agent with recovery task
3. For each agent with totalTokens=0 and age > 3min:
   - Kill and restart
4. Log actions to memory/watchdog-log.md

## Boot Recovery Logic (on session start)
1. python tools/ops.py status --compact
2. If unfinished checkpoints exist → list them
3. For critical tasks → auto-spawn recovery agents
4. For non-critical → report to Господин

## Resilient Spawn Rules
Every sub-agent task includes:
- Save checkpoint after each stage
- Write progress to PROGRESS.md
- On crash → next spawn reads PROGRESS.md and continues
