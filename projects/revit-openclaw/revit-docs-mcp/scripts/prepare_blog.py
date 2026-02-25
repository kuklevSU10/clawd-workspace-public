#!/usr/bin/env python3
"""Prepare Building Coder Blog data: clone repo -> parse -> chunk -> embed -> store in SQLite.

Run once (or re-run to update):
    python scripts/prepare_blog.py

Costs: ~$0.02 for 500 files x 5 chunks = 2500 chunks x 400 tokens (text-embedding-3-small).
"""
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

REPO_URL = "https://github.com/jeremytammik/tbc.git"
DATA_DIR = Path(__file__).parent.parent / "data" / "tbc_blog"
CACHE_DIR = Path(__file__).parent.parent / "cache"
CACHE_DB = CACHE_DIR / "docs.db"

# Chunking parameters
CHUNK_SIZE_WORDS = 400   # approx 400 words ~ 500 tokens
CHUNK_OVERLAP_WORDS = 50
MAX_CHUNK_CHARS = 2000
MIN_CHUNK_CHARS = 100

# Limits to control cost
MAX_FILES = 500
EMBEDDING_BATCH_SIZE = 100


def clone_or_update_repo():
    """Clone tbc repo with depth=1 or pull latest."""
    if not DATA_DIR.exists():
        print(f"[prepare_blog] Cloning {REPO_URL} -> {DATA_DIR}", flush=True)
        result = subprocess.run(
            ["git", "clone", "--depth=1", REPO_URL, str(DATA_DIR)],
            capture_output=False,
        )
        if result.returncode != 0:
            print("[prepare_blog] ERROR: git clone failed.", flush=True)
            sys.exit(1)
        print("[prepare_blog] Clone complete.", flush=True)
    else:
        print(f"[prepare_blog] Repo exists at {DATA_DIR}, pulling...", flush=True)
        subprocess.run(
            ["git", "-C", str(DATA_DIR), "pull", "--depth=1"],
            capture_output=False,
        )
        print("[prepare_blog] Pull complete.", flush=True)


def find_posts():
    """Find HTML and Markdown post files in the repo."""
    posts = []
    for ext in ["*.html", "*.md"]:
        posts.extend(DATA_DIR.rglob(ext))

    # Sort by name (roughly chronological for Jekyll blogs)
    posts.sort(key=lambda p: p.name)
    print(f"[prepare_blog] Found {len(posts)} files total.", flush=True)

    # Limit for cost control
    if len(posts) > MAX_FILES:
        posts = posts[-MAX_FILES:]  # take the most recent (last alphabetically)
        print(f"[prepare_blog] Limiting to {MAX_FILES} most recent files.", flush=True)

    return posts


def parse_and_chunk(post_file: Path) -> list[dict]:
    """Parse a single HTML/MD file into text chunks."""
    try:
        text = post_file.read_text(encoding="utf-8", errors="ignore")
    except Exception as e:
        print(f"[prepare_blog] Read error {post_file}: {e}", flush=True)
        return []

    # Strip HTML tags
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<script[^>]*>.*?</script>", " ", text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text).strip()

    if len(text) < MIN_CHUNK_CHARS:
        return []

    # Split into word-based chunks with overlap
    words = text.split()
    step = CHUNK_SIZE_WORDS - CHUNK_OVERLAP_WORDS
    chunks = []

    for i in range(0, len(words), step):
        chunk_words = words[i:i + CHUNK_SIZE_WORDS]
        chunk_text = " ".join(chunk_words)

        if len(chunk_text) < MIN_CHUNK_CHARS:
            continue

        chunk_text = chunk_text[:MAX_CHUNK_CHARS]  # hard cap
        chunk_idx = i // step

        chunks.append({
            "source": post_file.stem,
            "chunk_idx": chunk_idx,
            "text": chunk_text,
        })

    return chunks


def setup_db(conn: sqlite3.Connection):
    """Create blog_embeddings table if not exists."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS blog_embeddings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            chunk_idx INTEGER NOT NULL,
            text TEXT NOT NULL,
            embedding BLOB NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(source, chunk_idx)
        )
    """)
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_blog_source ON blog_embeddings(source)"
    )
    conn.commit()


def get_existing_keys(conn: sqlite3.Connection) -> set:
    """Return set of 'source_chunkidx' strings already embedded."""
    rows = conn.execute(
        "SELECT source || '_' || chunk_idx FROM blog_embeddings"
    ).fetchall()
    return {row[0] for row in rows}


def embed_and_store(conn: sqlite3.Connection, chunks: list[dict]):
    """Embed chunks via OpenAI and store in SQLite."""
    try:
        from openai import OpenAI
        import numpy as np
    except ImportError as e:
        print(f"[prepare_blog] Missing dependency: {e}", flush=True)
        print("[prepare_blog] Install: pip install openai numpy", flush=True)
        sys.exit(1)

    client = OpenAI()  # uses OPENAI_API_KEY from env

    print(f"[prepare_blog] Embedding {len(chunks)} chunks in batches of {EMBEDDING_BATCH_SIZE}...", flush=True)

    for batch_start in range(0, len(chunks), EMBEDDING_BATCH_SIZE):
        batch = chunks[batch_start:batch_start + EMBEDDING_BATCH_SIZE]
        texts = [c["text"] for c in batch]

        try:
            resp = client.embeddings.create(
                model="text-embedding-3-small",
                input=texts,
            )
        except Exception as e:
            print(f"[prepare_blog] OpenAI error at batch {batch_start}: {e}", flush=True)
            # Save what we have so far, then exit
            conn.commit()
            sys.exit(1)

        for chunk, emb_data in zip(batch, resp.data):
            emb_bytes = np.array(emb_data.embedding, dtype=np.float32).tobytes()
            conn.execute(
                """INSERT OR IGNORE INTO blog_embeddings
                   (source, chunk_idx, text, embedding)
                   VALUES (?, ?, ?, ?)""",
                (chunk["source"], chunk["chunk_idx"], chunk["text"], emb_bytes),
            )

        conn.commit()
        done = min(batch_start + EMBEDDING_BATCH_SIZE, len(chunks))
        print(f"[prepare_blog] Embedded {done}/{len(chunks)} chunks", flush=True)


def prepare():
    """Main preparation pipeline."""
    # 1. Clone / update repo
    clone_or_update_repo()

    # 2. Find post files
    posts = find_posts()

    # 3. Parse and chunk all posts
    all_chunks = []
    for post_file in posts:
        chunks = parse_and_chunk(post_file)
        all_chunks.extend(chunks)
    print(f"[prepare_blog] Total chunks parsed: {len(all_chunks)}", flush=True)

    # 4. Setup SQLite
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(CACHE_DB))
    setup_db(conn)

    # 5. Filter out already-embedded chunks
    existing_keys = get_existing_keys(conn)
    chunks_to_embed = [
        c for c in all_chunks
        if f"{c['source']}_{c['chunk_idx']}" not in existing_keys
    ]
    print(
        f"[prepare_blog] Already embedded: {len(existing_keys)} chunks. "
        f"Need to embed: {len(chunks_to_embed)} new chunks.",
        flush=True,
    )

    if not chunks_to_embed:
        print("[prepare_blog] Nothing to do. Index is up to date.", flush=True)
        conn.close()
        return

    # 6. Embed and store
    embed_and_store(conn, chunks_to_embed)
    conn.close()

    # 7. Summary
    conn2 = sqlite3.connect(str(CACHE_DB))
    total = conn2.execute("SELECT COUNT(*) FROM blog_embeddings").fetchone()[0]
    conn2.close()
    print(f"[prepare_blog] Done! Total embeddings in DB: {total}", flush=True)


if __name__ == "__main__":
    prepare()
