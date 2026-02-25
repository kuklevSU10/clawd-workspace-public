"""
git_autocommit.py -- Git auto-commit with ops.py logging

Runs: git add + commit + push
Logs: start/finish/fail to ops.db via ops.py
"""

import subprocess
import sys
import os
from datetime import datetime
from pathlib import Path

WORKSPACE = Path("C:/Users/kuklev.d.s/clawd")
OPS = str(WORKSPACE / "tools" / "ops.py")
JOB_NAME = "git-autocommit"


def run(cmd, **kwargs):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          cwd=str(WORKSPACE), **kwargs)


def ops(args):
    run([sys.executable, OPS] + args)


def main():
    ops(["cron", "start", "--job", JOB_NAME])

    try:
        # Check for changes
        status = run(["git", "status", "--porcelain"])
        if not status.stdout.strip():
            ops(["cron", "finish", "--job", JOB_NAME, "--result", "no changes"])
            print("[OK] No changes to commit", flush=True)
            return

        # Count changed files
        changed = len([l for l in status.stdout.strip().splitlines() if l.strip()])

        # Add all
        add = run(["git", "add", "-A"])
        if add.returncode != 0:
            ops(["cron", "fail", "--job", JOB_NAME, "--error", f"git add failed: {add.stderr[:100]}"])
            print(f"[ERROR] git add failed: {add.stderr}", flush=True)
            sys.exit(1)

        # Commit
        ts = datetime.now().strftime("%Y-%m-%d %H:%M")
        msg = f"auto: {ts} ({changed} files)"
        commit = run(["git", "commit", "-m", msg])
        if commit.returncode != 0:
            ops(["cron", "fail", "--job", JOB_NAME, "--error", f"commit failed: {commit.stderr[:100]}"])
            print(f"[ERROR] commit failed: {commit.stderr}", flush=True)
            sys.exit(1)

        # Push
        push = run(["git", "push", "origin", "main"])
        if push.returncode != 0:
            ops(["cron", "fail", "--job", JOB_NAME, "--error", f"push failed: {push.stderr[:100]}"])
            print(f"[ERROR] push failed: {push.stderr}", flush=True)
            sys.exit(1)

        result = f"{changed} files committed and pushed"
        ops(["cron", "finish", "--job", JOB_NAME, "--result", result])
        print(f"[OK] {result}", flush=True)

    except Exception as e:
        ops(["cron", "fail", "--job", JOB_NAME, "--error", str(e)[:200]])
        print(f"[ERROR] Exception: {e}", flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
