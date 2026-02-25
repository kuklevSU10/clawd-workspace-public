import textwrap

part2 = textwrap.dedent('''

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
''')

target = r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp\scripts\parse_tbc.py'
with open(target, 'a', encoding='utf-8') as f:
    f.write(part2)
print("Appended OK")
