"""
search_encyclopedias: Full-text search across construction encyclopedias.

Uses SQLite FTS5 for fast text search over our knowledge base:
- kladka (masonry/brickwork)
- monolit (concrete/monolithic)
- krovlya (roofing)
- fasad (facades)
- ovik (HVAC)
- electro (electrical)

On first run, indexes MD files into chunks (~500 tokens) in SQLite FTS5.
Subsequent searches use the pre-built index.
"""
import sqlite3
import os
import re
import sys
import hashlib

# Encyclopedia file paths
_SKILLS_DIR = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "skills")
)

_ENCYCLOPEDIA_FILES = {
    "kladka": os.path.join(_SKILLS_DIR, "kladka-expert", "ENCYCLOPEDIA_FINAL.md"),
    "monolit": os.path.join(_SKILLS_DIR, "monolit-expert", "ENCYCLOPEDIA_MONOLIT.md"),
    "krovlya": os.path.join(_SKILLS_DIR, "krovlya-expert", "ENCYCLOPEDIA_KROVLYA.md"),
    "fasad": os.path.join(_SKILLS_DIR, "fasad-expert", "ENCYCLOPEDIA_FASAD.md"),
    "ovik": os.path.join(_SKILLS_DIR, "ovik-expert", "ENCYCLOPEDIA_OVIK.md"),
    "electro": os.path.join(_SKILLS_DIR, "electro-expert", "ENCYCLOPEDIA_ELECTRO.md"),
}

_CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "cache")
_FTS_DB = os.path.join(_CACHE_DIR, "encyclopedias.db")

# Approximate tokens per chunk (1 token ~ 4 chars for Russian text)
_CHUNK_SIZE_CHARS = 2000  # ~500 tokens


async def search_encyclopedias(
    query: str,
    section: str = "all",
    top_k: int = 5,
) -> list[dict]:
    """Search construction encyclopedias for relevant knowledge.

    Args:
        query: Search query in Russian or English
            (e.g. "tolshchina kladki", "armatura perekrytiya")
        section: Which encyclopedia to search:
            kladka, monolit, krovlya, fasad, ovik, electro, or "all"
        top_k: Number of results to return (default 5)

    Returns:
        List of results with:
        - section: Encyclopedia name
        - heading: Section heading from the document
        - text: Relevant text chunk
        - rank: FTS5 relevance rank (lower = more relevant)
    """
    _ensure_index()

    conn = sqlite3.connect(_FTS_DB)
    try:
        # Build FTS5 query - escape special chars
        fts_query = _build_fts_query(query)
        if not fts_query:
            return [{"error": "Empty query after processing"}]

        if section == "all":
            rows = conn.execute(
                """
                SELECT section, heading, text, rank
                FROM encyclopedia_fts
                WHERE encyclopedia_fts MATCH ?
                ORDER BY rank
                LIMIT ?
                """,
                (fts_query, top_k),
            ).fetchall()
        else:
            section = section.lower().strip()
            if section not in _ENCYCLOPEDIA_FILES:
                return [{"error": f"Unknown section: {section}. "
                         f"Available: {', '.join(_ENCYCLOPEDIA_FILES.keys())}, all"}]
            rows = conn.execute(
                """
                SELECT section, heading, text, rank
                FROM encyclopedia_fts
                WHERE encyclopedia_fts MATCH ?
                  AND section = ?
                ORDER BY rank
                LIMIT ?
                """,
                (fts_query, section, top_k),
            ).fetchall()

        results = []
        for row in rows:
            results.append({
                "section": row[0],
                "heading": row[1],
                "text": row[2],
                "rank": round(row[3], 4),
            })
        return results if results else [{"message": "No results found", "query": query}]
    finally:
        conn.close()


def _build_fts_query(query: str) -> str:
    """Convert user query to FTS5 MATCH expression."""
    # Remove special FTS characters
    cleaned = re.sub(r'[^\w\s]', ' ', query, flags=re.UNICODE)
    words = cleaned.split()
    if not words:
        return ""
    # Use OR between words for broader matching
    # Each word gets a * suffix for prefix matching
    parts = [f'"{w}"' for w in words if len(w) >= 2]
    if not parts:
        return ""
    return " OR ".join(parts)


def _ensure_index():
    """Build FTS5 index if not exists or if source files changed."""
    os.makedirs(_CACHE_DIR, exist_ok=True)

    needs_rebuild = False
    if not os.path.exists(_FTS_DB):
        needs_rebuild = True
    else:
        # Check if any source file is newer than the database
        db_mtime = os.path.getmtime(_FTS_DB)
        for path in _ENCYCLOPEDIA_FILES.values():
            if os.path.exists(path) and os.path.getmtime(path) > db_mtime:
                needs_rebuild = True
                break

    if not needs_rebuild:
        # Also verify the FTS table exists
        conn = sqlite3.connect(_FTS_DB)
        try:
            conn.execute("SELECT count(*) FROM encyclopedia_fts LIMIT 1")
        except sqlite3.OperationalError:
            needs_rebuild = True
        finally:
            conn.close()

    if needs_rebuild:
        _build_index()


def _build_index():
    """Parse encyclopedia MD files and build FTS5 index."""
    print("[search_encyclopedias] Building FTS5 index...", file=sys.stderr, flush=True)

    conn = sqlite3.connect(_FTS_DB)
    try:
        # Drop and recreate
        conn.execute("DROP TABLE IF EXISTS encyclopedia_fts")
        conn.execute("""
            CREATE VIRTUAL TABLE encyclopedia_fts USING fts5(
                section,
                heading,
                text,
                tokenize='unicode61'
            )
        """)

        total_chunks = 0
        for section_name, filepath in _ENCYCLOPEDIA_FILES.items():
            if not os.path.exists(filepath):
                print(
                    f"[search_encyclopedias] WARNING: {filepath} not found, skipping",
                    file=sys.stderr, flush=True,
                )
                continue

            chunks = _parse_md_to_chunks(filepath, section_name)
            for heading, text in chunks:
                conn.execute(
                    "INSERT INTO encyclopedia_fts (section, heading, text) VALUES (?, ?, ?)",
                    (section_name, heading, text),
                )
                total_chunks += 1

        conn.commit()
        print(
            f"[search_encyclopedias] Index built: {total_chunks} chunks from "
            f"{len(_ENCYCLOPEDIA_FILES)} files",
            file=sys.stderr, flush=True,
        )
    finally:
        conn.close()


def _parse_md_to_chunks(filepath: str, section_name: str) -> list[tuple[str, str]]:
    """Parse a Markdown file into (heading, text) chunks of ~500 tokens."""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Split by headings (## or ###)
    parts = re.split(r'^(#{1,3}\s+.+)$', content, flags=re.MULTILINE)

    chunks = []
    current_heading = section_name
    current_text = ""

    for part in parts:
        part = part.strip()
        if not part:
            continue

        if re.match(r'^#{1,3}\s+', part):
            # This is a heading
            # First, flush accumulated text
            if current_text.strip():
                for chunk in _split_long_text(current_text, _CHUNK_SIZE_CHARS):
                    chunks.append((current_heading, chunk))
            current_heading = part.lstrip('#').strip()
            current_text = ""
        else:
            current_text += "\n" + part

    # Don't forget the last section
    if current_text.strip():
        for chunk in _split_long_text(current_text, _CHUNK_SIZE_CHARS):
            chunks.append((current_heading, chunk))

    return chunks


def _split_long_text(text: str, max_chars: int) -> list[str]:
    """Split text into chunks of approximately max_chars."""
    text = text.strip()
    if len(text) <= max_chars:
        return [text]

    chunks = []
    # Try to split on paragraph boundaries
    paragraphs = text.split("\n\n")
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 2 > max_chars and current:
            chunks.append(current.strip())
            current = para
        else:
            current += "\n\n" + para if current else para

    if current.strip():
        chunks.append(current.strip())

    return chunks
