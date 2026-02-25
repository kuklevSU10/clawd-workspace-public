"""Migrate legacy checkpoint data into ops.db"""
import json
import sqlite3
import os
from datetime import datetime

DB_PATH = r"C:\Users\kuklev.d.s\clawd\data\ops.db"

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

migrated = 0

# --- Source 1: memory/checkpoints/index.json ---
index_path = r"C:\Users\kuklev.d.s\clawd\memory\checkpoints\index.json"
if os.path.exists(index_path):
    with open(index_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    for ckpt in data.get("checkpoints", []):
        ckpt_id = ckpt["id"]
        # Check if already migrated
        c.execute("SELECT COUNT(*) FROM checkpoints WHERE id=?", (ckpt_id,))
        if c.fetchone()[0] > 0:
            print(f"[SKIP] Already exists: {ckpt_id}", flush=True)
            continue

        # Read .md file for 'done' content
        md_path = ckpt.get("file", "")
        done_text = None
        if md_path and os.path.exists(md_path):
            with open(md_path, "r", encoding="utf-8") as mf:
                done_text = mf.read()[:2000]  # truncate to 2KB

        c.execute(
            "INSERT INTO checkpoints (id, project, label, done, next_step, questions, files_snapshot, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                ckpt_id,
                ckpt.get("project", "general"),
                ckpt.get("label", ""),
                done_text,
                ckpt.get("next_step", ""),
                None,
                None,
                ckpt.get("ts", datetime.now().isoformat()),
            )
        )
        migrated += 1
        print(f"[OK] Migrated from index.json: {ckpt_id}", flush=True)

    conn.commit()
    print(f"[OK] Source 1 done: {migrated} checkpoints from index.json", flush=True)
else:
    print(f"[WARN] Not found: {index_path}", flush=True)

# --- Source 2: projects/vor-analysis/checkpoint.json ---
vor_path = r"C:\Users\kuklev.d.s\clawd\projects\vor-analysis\checkpoint.json"
if os.path.exists(vor_path):
    with open(vor_path, "r", encoding="utf-8") as f:
        vor = json.load(f)

    ckpt_id = "ckpt_vor_analysis_legacy"
    c.execute("SELECT COUNT(*) FROM checkpoints WHERE id=?", (ckpt_id,))
    if c.fetchone()[0] > 0:
        print(f"[SKIP] Already exists: {ckpt_id}", flush=True)
    else:
        # Construct meaningful fields
        label = f"VOR Analysis: {vor.get('status', 'unknown')}"
        done = vor.get("note", "")
        progress = vor.get("progress", {})
        step_num = progress.get("step", 0)
        steps = progress.get("steps", [])
        next_step = steps[step_num] if step_num < len(steps) else ""
        created = vor.get("lastUpdate", datetime.now().isoformat())
        files_info = json.dumps(vor.get("files_expected", {}), ensure_ascii=False)

        c.execute(
            "INSERT INTO checkpoints (id, project, label, done, next_step, questions, files_snapshot, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (ckpt_id, "vor-analysis", label, done, next_step, None, files_info, created)
        )
        migrated += 1
        conn.commit()
        print(f"[OK] Migrated from vor-analysis: {ckpt_id}", flush=True)
else:
    print(f"[WARN] Not found: {vor_path}", flush=True)

# --- Log migration event ---
c.execute(
    "INSERT INTO work_events (event_type, project, message, created_at) VALUES (?, ?, ?, ?)",
    ("milestone", "ops-system", f"Migration completed: {migrated} checkpoints migrated", datetime.now().isoformat())
)
conn.commit()
conn.close()

print(f"\n[DONE] Total migrated: {migrated}", flush=True)
