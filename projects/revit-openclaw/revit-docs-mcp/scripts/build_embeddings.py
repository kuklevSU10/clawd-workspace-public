#!/usr/bin/env python3
"""
Build OpenAI embeddings for tbc_posts and store in tbc_embeddings table.
Model: text-embedding-3-small (1536 dim)
Batch: 100 posts at a time
Stores: JSON bytes in tbc_embeddings.embedding (post_id, embedding BLOB)
"""
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

CACHE_DB = Path(__file__).parent.parent / "cache" / "docs.db"
MODEL = "text-embedding-3-small"
BATCH_SIZE = 50
# text-embedding-3-small: $0.02 per 1M tokens
COST_PER_TOKEN = 0.02 / 1_000_000
AVG_TOKENS_PER_TEXT = 120  # title + text[:500] ~ 120 tokens avg


def get_api_key():
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        keyfile = Path(r"C:\Users\kuklev.d.s\clawd\.openai_key")
        if keyfile.exists():
            key = keyfile.read_text().strip()
    if not key:
        print("[embeddings] ERROR: OPENAI_API_KEY not found", flush=True)
        sys.exit(1)
    return key


def setup_embeddings_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tbc_embeddings (
            post_id INTEGER PRIMARY KEY,
            embedding BLOB NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()


def get_existing_ids(conn):
    rows = conn.execute("SELECT post_id FROM tbc_embeddings").fetchall()
    return {r[0] for r in rows}


def build_embed_text(title, text):
    """Build the text to embed: title + first 500 chars of text."""
    t = (title or "").strip()
    body = (text or "")[:500]
    return t + "\n" + body


def main():
    from openai import OpenAI
    import numpy as np

    api_key = get_api_key()
    client = OpenAI(api_key=api_key)

    conn = sqlite3.connect(str(CACHE_DB))
    setup_embeddings_table(conn)

    existing_ids = get_existing_ids(conn)
    print("[embeddings] Already embedded: {} posts".format(len(existing_ids)), flush=True)

    # Load all posts not yet embedded
    rows = conn.execute(
        "SELECT id, title, text FROM tbc_posts"
    ).fetchall()

    to_process = [(r[0], r[1], r[2]) for r in rows if r[0] not in existing_ids]
    print("[embeddings] Need to embed: {} posts".format(len(to_process)), flush=True)

    if not to_process:
        print("[embeddings] Nothing to do!", flush=True)
        conn.close()
        return

    # Estimate cost
    est_tokens = len(to_process) * AVG_TOKENS_PER_TEXT
    est_cost = est_tokens * COST_PER_TOKEN
    print("[embeddings] Estimated cost: ${:.4f} ({} posts x ~{} tokens)".format(
        est_cost, len(to_process), AVG_TOKENS_PER_TEXT), flush=True)

    total_done = 0

    for batch_start in range(0, len(to_process), BATCH_SIZE):
        batch = to_process[batch_start:batch_start + BATCH_SIZE]
        ids = [b[0] for b in batch]
        texts = [build_embed_text(b[1], b[2]) for b in batch]

        # Retry up to 3 times with exponential backoff
        resp = None
        for attempt in range(3):
            try:
                resp = client.embeddings.create(model=MODEL, input=texts)
                break
            except Exception as e:
                wait_secs = 10 * (2 ** attempt)
                print("[embeddings] OpenAI error (attempt {}): {}. Retrying in {}s...".format(
                    attempt + 1, e, wait_secs), flush=True)
                time.sleep(wait_secs)
        if resp is None:
            import traceback
            print("[embeddings] Failed after 3 attempts. Saving progress and exiting.", flush=True)
            traceback.print_exc()
            conn.commit()
            conn.close()
            sys.exit(1)

        for post_id, emb_data in zip(ids, resp.data):
            emb_bytes = json.dumps(emb_data.embedding).encode("utf-8")
            conn.execute(
                "INSERT OR REPLACE INTO tbc_embeddings (post_id, embedding) VALUES (?, ?)",
                (post_id, emb_bytes)
            )

        conn.commit()
        total_done += len(batch)
        print("[embeddings] Done {}/{} posts".format(total_done, len(to_process)), flush=True)
        # Delay to avoid rate limits
        time.sleep(2)

    total = conn.execute("SELECT COUNT(*) FROM tbc_embeddings").fetchone()[0]
    print("[embeddings] Complete! Total embeddings: {}".format(total), flush=True)
    actual_cost = total_done * AVG_TOKENS_PER_TEXT * COST_PER_TOKEN
    print("[embeddings] Estimated actual cost: ${:.4f}".format(actual_cost), flush=True)
    conn.close()


if __name__ == "__main__":
    main()
