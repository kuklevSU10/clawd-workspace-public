"""
ops.py -- Unified OPS system for AI workspace
Checkpoints, cron logs, agent logs, work events.

Usage:
  python tools/ops.py checkpoint save --project X --label "..." --done "..." --next "..."
  python tools/ops.py checkpoint list [--project X] [--limit 20]
  python tools/ops.py checkpoint status
  python tools/ops.py checkpoint recover --id ckpt_XXX

  python tools/ops.py cron start --job "name"
  python tools/ops.py cron finish --job "name" --result "..."
  python tools/ops.py cron fail --job "name" --error "..."
  python tools/ops.py cron history [--job X] [--limit 20]

  python tools/ops.py agent start --name "X" --session "sess-abc"
  python tools/ops.py agent finish --session "sess-abc" --result "..."
  python tools/ops.py agent fail --session "sess-abc" --error "..."
  python tools/ops.py agent history [--limit 20]

  python tools/ops.py status [--compact]
"""

import argparse
import json
import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

WORKSPACE = Path("C:/Users/kuklev.d.s/clawd")
DB_PATH = WORKSPACE / "data" / "ops.db"


def get_conn():
    if not DB_PATH.exists():
        print("[ERROR] ops.db not found. Run ops_init_db.py first.", flush=True)
        sys.exit(1)
    return sqlite3.connect(str(DB_PATH))


def now_iso():
    return datetime.now().isoformat()


def now_id():
    return datetime.now().strftime("%Y%m%d_%H%M%S")


# --- Checkpoint commands ---

def checkpoint_save(args):
    conn = get_conn()
    c = conn.cursor()
    ckpt_id = f"ckpt_{now_id()}"
    project = args.project or "general"
    label = args.label or f"Checkpoint {now_id()}"

    c.execute(
        "INSERT INTO checkpoints (id, project, label, done, next_step, questions, files_snapshot, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (ckpt_id, project, label, args.done, args.next, args.questions, None, now_iso())
    )
    conn.commit()

    # Also log as work_event
    c.execute(
        "INSERT INTO work_events (event_type, project, message, created_at) VALUES (?, ?, ?, ?)",
        ("checkpoint", project, f"Saved: {label}", now_iso())
    )
    conn.commit()
    conn.close()

    print(f"[OK] Checkpoint saved: {ckpt_id}", flush=True)
    print(f"[OK] Project: {project} | Label: {label}", flush=True)
    return ckpt_id


def checkpoint_list(args):
    conn = get_conn()
    c = conn.cursor()
    limit = args.limit or 20
    if hasattr(args, 'project') and args.project:
        c.execute(
            "SELECT id, project, label, created_at FROM checkpoints WHERE project=? ORDER BY created_at DESC LIMIT ?",
            (args.project, limit)
        )
    else:
        c.execute(
            "SELECT id, project, label, created_at FROM checkpoints ORDER BY created_at DESC LIMIT ?",
            (limit,)
        )
    rows = c.fetchall()
    conn.close()

    if not rows:
        print("[INFO] No checkpoints found.", flush=True)
        return

    print(f"\n{'ID':<28} {'Project':<22} {'Label':<35} {'Time':<20}", flush=True)
    print("-" * 108, flush=True)
    for r in rows:
        ts = r[3][:16].replace("T", " ") if r[3] else ""
        print(f"{r[0]:<28} {r[1]:<22} {r[2][:33]:<35} {ts:<20}", flush=True)


def checkpoint_status(args):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM checkpoints")
    total = c.fetchone()[0]
    c.execute("SELECT id, project, label, next_step, created_at FROM checkpoints ORDER BY created_at DESC LIMIT 1")
    last = c.fetchone()
    conn.close()

    print(f"\n[CHECKPOINTS] Total: {total}", flush=True)
    if last:
        ts = last[4][:16].replace("T", " ") if last[4] else ""
        print(f"  Last: {last[0]} ({last[1]})", flush=True)
        print(f"  Label: {last[2]}", flush=True)
        print(f"  Next: {last[3] or '(not set)'}", flush=True)
        print(f"  Time: {ts}", flush=True)


def checkpoint_recover(args):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM checkpoints WHERE id=? OR id LIKE ?", (args.id, f"%{args.id}%"))
    row = c.fetchone()
    conn.close()

    if not row:
        print(f"[ERROR] Checkpoint not found: {args.id}", flush=True)
        sys.exit(1)

    cols = ["id", "project", "label", "done", "next_step", "questions", "files_snapshot", "created_at"]
    for i, col in enumerate(cols):
        val = row[i] or "(empty)"
        print(f"  {col}: {val}", flush=True)


# --- Cron commands ---

def cron_start(args):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "INSERT INTO cron_runs (job_name, started_at, status) VALUES (?, ?, ?)",
        (args.job, now_iso(), "running")
    )
    run_id = c.lastrowid
    conn.commit()
    conn.close()
    print(f"[OK] Cron started: {args.job} (run_id={run_id})", flush=True)
    return run_id


def cron_finish(args):
    conn = get_conn()
    c = conn.cursor()
    # SQLite does not support UPDATE ... ORDER BY ... LIMIT — use subquery
    c.execute(
        "UPDATE cron_runs SET finished_at=?, status='success', result=? "
        "WHERE id=(SELECT id FROM cron_runs WHERE job_name=? AND status='running' "
        "ORDER BY started_at DESC LIMIT 1)",
        (now_iso(), args.result, args.job)
    )
    if c.rowcount == 0:
        # fallback: update last run regardless of status
        c.execute(
            "UPDATE cron_runs SET finished_at=?, status='success', result=? "
            "WHERE id=(SELECT id FROM cron_runs WHERE job_name=? "
            "ORDER BY started_at DESC LIMIT 1)",
            (now_iso(), args.result, args.job)
        )
    # Log work event on success (consistent with cron_fail)
    c.execute(
        "INSERT INTO work_events (event_type, project, message, created_at) VALUES (?, ?, ?, ?)",
        ("cron_ok", args.job, f"Cron finished: {args.result or 'ok'}", now_iso())
    )
    conn.commit()
    conn.close()
    print(f"[OK] Cron finished: {args.job}", flush=True)


def cron_fail(args):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "UPDATE cron_runs SET finished_at=?, status='failed', error=? "
        "WHERE id=(SELECT id FROM cron_runs WHERE job_name=? AND status='running' ORDER BY started_at DESC LIMIT 1)",
        (now_iso(), args.error, args.job)
    )
    conn.commit()

    # Log work event
    c.execute(
        "INSERT INTO work_events (event_type, project, message, created_at) VALUES (?, ?, ?, ?)",
        ("cron_fail", args.job, f"Cron failed: {args.error}", now_iso())
    )
    conn.commit()
    conn.close()
    print(f"[OK] Cron failed: {args.job} -- {args.error}", flush=True)


def cron_history(args):
    conn = get_conn()
    c = conn.cursor()
    limit = args.limit or 20
    if hasattr(args, 'job') and args.job:
        c.execute(
            "SELECT id, job_name, started_at, finished_at, status, result, error "
            "FROM cron_runs WHERE job_name=? ORDER BY started_at DESC LIMIT ?",
            (args.job, limit)
        )
    else:
        c.execute(
            "SELECT id, job_name, started_at, finished_at, status, result, error "
            "FROM cron_runs ORDER BY started_at DESC LIMIT ?",
            (limit,)
        )
    rows = c.fetchall()
    conn.close()

    if not rows:
        print("[INFO] No cron runs found.", flush=True)
        return

    print(f"\n{'ID':<6} {'Job':<22} {'Status':<10} {'Started':<20} {'Result/Error':<30}", flush=True)
    print("-" * 90, flush=True)
    for r in rows:
        ts = r[2][:16].replace("T", " ") if r[2] else ""
        info = r[5] or r[6] or ""
        print(f"{r[0]:<6} {r[1]:<22} {r[4] or '':<10} {ts:<20} {str(info)[:28]:<30}", flush=True)


# --- Agent commands ---

def agent_start(args):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "INSERT INTO agent_runs (agent_name, session_key, model, task_summary, started_at, status) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (args.name, args.session or None, args.model or None,
         args.task or None, now_iso(), "running")
    )
    run_id = c.lastrowid
    conn.commit()

    # Log work event
    c.execute(
        "INSERT INTO work_events (event_type, project, message, created_at) VALUES (?, ?, ?, ?)",
        ("agent_start", args.name, f"Agent started: {args.name} (session={args.session})", now_iso())
    )
    conn.commit()
    conn.close()
    print(f"[OK] Agent started: {args.name} (run_id={run_id})", flush=True)
    return run_id


def agent_finish(args):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "UPDATE agent_runs SET finished_at=?, status='completed', result=? "
        "WHERE id=(SELECT id FROM agent_runs WHERE session_key=? AND status='running' "
        "ORDER BY started_at DESC LIMIT 1)",
        (now_iso(), args.result, args.session)
    )
    conn.commit()
    conn.close()
    print(f"[OK] Agent finished: session={args.session}", flush=True)


def agent_fail(args):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "UPDATE agent_runs SET finished_at=?, status='failed', error=? "
        "WHERE id=(SELECT id FROM agent_runs WHERE session_key=? AND status='running' "
        "ORDER BY started_at DESC LIMIT 1)",
        (now_iso(), args.error, args.session)
    )
    conn.commit()

    c.execute(
        "INSERT INTO work_events (event_type, project, message, created_at) VALUES (?, ?, ?, ?)",
        ("agent_fail", None, f"Agent failed: {args.session} -- {args.error}", now_iso())
    )
    conn.commit()
    conn.close()
    print(f"[OK] Agent failed: session={args.session}", flush=True)


def agent_history(args):
    conn = get_conn()
    c = conn.cursor()
    limit = args.limit or 20
    c.execute(
        "SELECT id, agent_name, session_key, status, started_at, result, error "
        "FROM agent_runs ORDER BY started_at DESC LIMIT ?",
        (limit,)
    )
    rows = c.fetchall()
    conn.close()

    if not rows:
        print("[INFO] No agent runs found.", flush=True)
        return

    print(f"\n{'ID':<6} {'Agent':<20} {'Status':<12} {'Started':<20} {'Result/Error':<30}", flush=True)
    print("-" * 90, flush=True)
    for r in rows:
        ts = r[4][:16].replace("T", " ") if r[4] else ""
        info = r[5] or r[6] or ""
        print(f"{r[0]:<6} {r[1]:<20} {r[3] or '':<12} {ts:<20} {str(info)[:28]:<30}", flush=True)


# --- Status command ---

def cmd_status(args):
    conn = get_conn()
    c = conn.cursor()

    compact = hasattr(args, 'compact') and args.compact

    # Checkpoints
    c.execute("SELECT COUNT(*) FROM checkpoints")
    ckpt_total = c.fetchone()[0]
    c.execute("SELECT id, project, label, created_at FROM checkpoints ORDER BY created_at DESC LIMIT 1")
    last_ckpt = c.fetchone()

    # Active agents
    c.execute("SELECT COUNT(*) FROM agent_runs WHERE status='running'")
    agents_active = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM agent_runs")
    agents_total = c.fetchone()[0]

    # Cron
    c.execute("SELECT COUNT(*) FROM cron_runs WHERE status='running'")
    cron_active = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM cron_runs")
    cron_total = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM cron_runs WHERE status='failed'")
    cron_failed = c.fetchone()[0]

    # Recent events
    c.execute("SELECT event_type, project, message, created_at FROM work_events ORDER BY created_at DESC LIMIT 5")
    events = c.fetchall()

    conn.close()

    if compact:
        last_label = last_ckpt[2][:30] if last_ckpt else "none"
        print(
            f"OPS: ckpt={ckpt_total} agents={agents_active}/{agents_total} "
            f"cron={cron_active}/{cron_total}(fail={cron_failed}) last=[{last_label}]",
            flush=True
        )
        return

    # Full output
    print("\n=== OPS STATUS ===", flush=True)
    print(f"\n[CHECKPOINTS] Total: {ckpt_total}", flush=True)
    if last_ckpt:
        ts = last_ckpt[3][:16].replace("T", " ") if last_ckpt[3] else ""
        print(f"  Last: {last_ckpt[0]} ({last_ckpt[1]})", flush=True)
        print(f"  Label: {last_ckpt[2]}", flush=True)
        print(f"  Time: {ts}", flush=True)

    print(f"\n[AGENTS] Active: {agents_active} | Total runs: {agents_total}", flush=True)
    print(f"[CRON] Active: {cron_active} | Total: {cron_total} | Failed: {cron_failed}", flush=True)

    if events:
        print(f"\n[RECENT EVENTS]", flush=True)
        for ev in events:
            ts = ev[3][:16].replace("T", " ") if ev[3] else ""
            proj = ev[1] or "-"
            print(f"  {ts} [{ev[0]}] {proj}: {ev[2][:60]}", flush=True)

    print("\n=== END ===", flush=True)


# --- Main / argparse ---

def main():
    parser = argparse.ArgumentParser(description="OPS System - unified workspace operations")
    subparsers = parser.add_subparsers(dest="domain")

    # --- checkpoint ---
    p_ckpt = subparsers.add_parser("checkpoint", help="Checkpoint management")
    ckpt_sub = p_ckpt.add_subparsers(dest="action")

    p_cs = ckpt_sub.add_parser("save", help="Save checkpoint")
    p_cs.add_argument("--project", "-p", help="Project name")
    p_cs.add_argument("--label", "-l", help="Checkpoint label")
    p_cs.add_argument("--done", "-d", help="What was done")
    p_cs.add_argument("--next", "-n", help="Next step")
    p_cs.add_argument("--questions", "-q", help="Open questions")

    p_cl = ckpt_sub.add_parser("list", help="List checkpoints")
    p_cl.add_argument("--project", "-p", help="Filter by project")
    p_cl.add_argument("--limit", type=int, default=20)

    ckpt_sub.add_parser("status", help="Checkpoint status summary")

    p_cr = ckpt_sub.add_parser("recover", help="Recover/view checkpoint")
    p_cr.add_argument("--id", required=True, help="Checkpoint ID")

    # --- cron ---
    p_cron = subparsers.add_parser("cron", help="Cron run logging")
    cron_sub = p_cron.add_subparsers(dest="action")

    p_crs = cron_sub.add_parser("start", help="Log cron start")
    p_crs.add_argument("--job", required=True, help="Job name")

    p_crf = cron_sub.add_parser("finish", help="Log cron success")
    p_crf.add_argument("--job", required=True)
    p_crf.add_argument("--result", default="")

    p_crx = cron_sub.add_parser("fail", help="Log cron failure")
    p_crx.add_argument("--job", required=True)
    p_crx.add_argument("--error", required=True)

    p_crh = cron_sub.add_parser("history", help="Cron history")
    p_crh.add_argument("--job", help="Filter by job")
    p_crh.add_argument("--limit", type=int, default=20)

    # --- agent ---
    p_agent = subparsers.add_parser("agent", help="Agent run logging")
    agent_sub = p_agent.add_subparsers(dest="action")

    p_as = agent_sub.add_parser("start", help="Log agent start")
    p_as.add_argument("--name", required=True, help="Agent name")
    p_as.add_argument("--session", help="Session key")
    p_as.add_argument("--model", help="Model name")
    p_as.add_argument("--task", help="Task summary")

    p_af = agent_sub.add_parser("finish", help="Log agent finish")
    p_af.add_argument("--session", required=True)
    p_af.add_argument("--result", default="")

    p_ax = agent_sub.add_parser("fail", help="Log agent failure")
    p_ax.add_argument("--session", required=True)
    p_ax.add_argument("--error", required=True)

    p_ah = agent_sub.add_parser("history", help="Agent history")
    p_ah.add_argument("--limit", type=int, default=20)

    # --- status ---
    p_st = subparsers.add_parser("status", help="Full status dashboard")
    p_st.add_argument("--compact", action="store_true", help="One-line output")

    args = parser.parse_args()

    if args.domain == "checkpoint":
        if args.action == "save": checkpoint_save(args)
        elif args.action == "list": checkpoint_list(args)
        elif args.action == "status": checkpoint_status(args)
        elif args.action == "recover": checkpoint_recover(args)
        else: p_ckpt.print_help()
    elif args.domain == "cron":
        if args.action == "start": cron_start(args)
        elif args.action == "finish": cron_finish(args)
        elif args.action == "fail": cron_fail(args)
        elif args.action == "history": cron_history(args)
        else: p_cron.print_help()
    elif args.domain == "agent":
        if args.action == "start": agent_start(args)
        elif args.action == "finish": agent_finish(args)
        elif args.action == "fail": agent_fail(args)
        elif args.action == "history": agent_history(args)
        else: p_agent.print_help()
    elif args.domain == "status":
        cmd_status(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
