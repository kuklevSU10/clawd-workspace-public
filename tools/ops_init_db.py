"""Create ops.db with schema. Run once."""
import sqlite3
import os

DB_DIR = os.path.join("C:\\Users\\kuklev.d.s\\clawd", "data")
DB_PATH = os.path.join(DB_DIR, "ops.db")

os.makedirs(DB_DIR, exist_ok=True)

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS checkpoints (
    id TEXT PRIMARY KEY,
    project TEXT NOT NULL,
    label TEXT NOT NULL,
    done TEXT,
    next_step TEXT,
    questions TEXT,
    files_snapshot TEXT,
    created_at TEXT NOT NULL
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS cron_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_name TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT,
    result TEXT,
    error TEXT
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS agent_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_name TEXT NOT NULL,
    session_key TEXT,
    model TEXT,
    task_summary TEXT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT,
    result TEXT,
    tokens_used INTEGER,
    error TEXT
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS work_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    project TEXT,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
)
""")

conn.commit()

# Verify tables
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in c.fetchall()]
print(f"[OK] DB created: {DB_PATH}", flush=True)
print(f"[OK] Tables: {', '.join(tables)}", flush=True)

conn.close()
