#!/usr/bin/env python3
"""
Parse Building Coder Blog .htm files into SQLite tbc_posts table.
Uses chrono-data.json for title/date metadata.
Extracts text and code snippets from HTML.
"""
import json
import os
import re
import sqlite3
import sys
from html.parser import HTMLParser
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data" / "tbc_blog" / "a"
CACHE_DB = Path(__file__).parent.parent / "cache" / "docs.db"
CHRONO_JSON = DATA_DIR / "toc" / "chrono-data.json"
BLOG_BASE = "https://thebuildingcoder.typepad.com/blog"
MAX_WORDS = 1500


class TBCParser(HTMLParser):
    """Extract text and code from TBC .htm files."""

    def __init__(self):
        super().__init__()
        self.text_parts = []
        self.code_parts = []
        self._in_code = False
        self._in_script = False
        self._in_style = False
        self._code_buf = []
        self._skip_tags = {"script", "style", "nav", "head"}
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t in self._skip_tags:
            self._skip_depth += 1
        if t in ("pre", "code"):
            self._in_code = True
            self._code_buf = []

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in self._skip_tags:
            self._skip_depth = max(0, self._skip_depth - 1)
        if t in ("pre", "code"):
            if self._in_code and self._code_buf:
                snippet = "".join(self._code_buf).strip()
                if len(snippet) > 30:
                    self.code_parts.append(snippet)
            self._in_code = False
            self._code_buf = []

    def handle_data(self, data):
        if self._skip_depth > 0:
            return
        text = data.strip()
        if not text:
            return
        if self._in_code:
            self._code_buf.append(data)
        else:
            self.text_parts.append(text)

    def get_text(self, max_words=MAX_WORDS):
        full = " ".join(self.text_parts)
        full = re.sub(r"\s+", " ", full).strip()
        words = full.split()
        return " ".join(words[:max_words])

    def get_code(self):
        return "\n---\n".join(self.code_parts)


def build_url(post_meta):
    """Build TypePad blog URL from post metadata."""
    year = post_meta['year']
    month = post_meta['month']
    fname = post_meta['file']
    import re as _re
    slug = _re.sub(r'^\d+_', '', fname)
    slug = _re.sub(r'\.htm$', '', slug)
    slug = slug.replace('_', '-')
    return "{}/{}/{:02d}/{}.html".format(BLOG_BASE, year, month, slug)


def setup_db(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tbc_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_num INTEGER UNIQUE,
            title TEXT,
            text TEXT,
            code_snippets TEXT,
            url TEXT,
            has_code INTEGER DEFAULT 0,
            date TEXT
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_tbc_postnum ON tbc_posts(post_num)")
    conn.commit()


def get_existing_nums(conn):
    rows = conn.execute("SELECT post_num FROM tbc_posts").fetchall()
    return {r[0] for r in rows}


def parse_file(htm_path):
    try:
        content = htm_path.read_text(encoding="utf-8", errors="ignore")
    except Exception as e:
        print("  ERROR reading {}: {}".format(htm_path, e), flush=True)
        return None, None, False
    parser = TBCParser()
    parser.feed(content)
    text = parser.get_text(MAX_WORDS)
    code = parser.get_code()
    has_code = bool(code and len(code) > 30)
    return text, code, has_code


def main():
    print("[parse_tbc] Loading chrono-data.json...", flush=True)
    meta_list = json.loads(CHRONO_JSON.read_text(encoding="utf-8")).get("posts", [])
    print("[parse_tbc] Found {} post entries.".format(len(meta_list)), flush=True)

    CACHE_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(CACHE_DB))
    setup_db(conn)
    existing = get_existing_nums(conn)
    print("[parse_tbc] Already indexed: {} posts.".format(len(existing)), flush=True)

    inserted = 0
    skipped = 0
    errors = 0

    for i, meta in enumerate(meta_list):
        post_num = meta["num"]
        fname = meta["file"]

        if post_num in existing:
            skipped += 1
            continue

        htm_path = DATA_DIR / fname
        if not htm_path.exists():
            errors += 1
            continue

        title = meta.get("title", "")
        date = meta.get("date", "")
        url = build_url(meta)

        text, code, has_code = parse_file(htm_path)
        if text is None:
            errors += 1
            continue

        conn.execute(
            "INSERT OR REPLACE INTO tbc_posts "
            "(post_num, title, text, code_snippets, url, has_code, date) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (post_num, title, text, code, url, int(has_code), date)
        )

        inserted += 1
        if inserted % 200 == 0:
            conn.commit()
            print("[parse_tbc] Progress: {}/{} files, {} inserted".format(
                i+1, len(meta_list), inserted), flush=True)

    conn.commit()
    total = conn.execute("SELECT COUNT(*) FROM tbc_posts").fetchone()[0]
    print("[parse_tbc] Done. Inserted: {}, Skipped: {}, Errors: {}".format(
        inserted, skipped, errors), flush=True)
    print("[parse_tbc] Total rows in tbc_posts: {}".format(total), flush=True)
    conn.close()


if __name__ == "__main__":
    main()
