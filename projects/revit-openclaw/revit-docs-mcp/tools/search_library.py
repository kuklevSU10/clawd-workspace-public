"""
search_library: Semantic search across Building Coder Blog (Jeremy Tammik, ~2081 posts).

Uses OpenAI text-embedding-3-small + cosine similarity against pre-built SQLite index.

Setup (one-time):
    python scripts/parse_tbc.py
    python scripts/build_embeddings.py

Requires:
    OPENAI_API_KEY environment variable (or C:\\Users\\kuklev.d.s\\clawd\\.openai_key)
"""
import json
import os
import sqlite3
from pathlib import Path

_CACHE_DB = Path(__file__).parent.parent / "cache" / "docs.db"

# In-memory cache: list of (post_id, embedding_array)
_EMBEDDING_CACHE = None
_CACHE_LOADED = False

# REVIT API terms that trigger execute_revit_code hint
_REVIT_TERMS = {
    "filteredElementCollector", "FilteredElementCollector",
    "BuiltInParameter", "BuiltInCategory", "Transaction",
    "ElementId", "Document", "UIApplication", "ExternalCommand",
    "IExternalCommand", "Parameter", "FamilyInstance",
    "LocationCurve", "LocationPoint", "XYZ", "BoundingBox",
    "Wall", "Floor", "Ceiling", "Room", "Level",
    "collector", "revit api", "revit", "addin", "add-in",
    "IronPython", "pyrevit", "dynamo",
}


def _get_api_key():
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        kf = Path(r"C:\Users\kuklev.d.s\clawd\.openai_key")
        if kf.exists():
            key = kf.read_text().strip()
    return key


def _load_embeddings(conn):
    """Load all embeddings into memory (cached)."""
    global _EMBEDDING_CACHE, _CACHE_LOADED
    if _CACHE_LOADED:
        return _EMBEDDING_CACHE

    import numpy as np
    rows = conn.execute(
        "SELECT post_id, embedding FROM tbc_embeddings"
    ).fetchall()

    cache = []
    for post_id, emb_bytes in rows:
        try:
            emb = json.loads(emb_bytes.decode("utf-8"))
            arr = np.array(emb, dtype=np.float32)
            norm = float(np.linalg.norm(arr))
            if norm > 1e-8:
                arr /= norm  # pre-normalize for fast dot product
                cache.append((post_id, arr))
        except Exception:
            pass

    _EMBEDDING_CACHE = cache
    _CACHE_LOADED = True
    return cache


def _cosine_top_n(query_vec, cache, top_n, code_only_ids=None):
    """Fast cosine similarity search. Returns list of (post_id, score)."""
    import numpy as np
    q = query_vec / (float(np.linalg.norm(query_vec)) + 1e-8)

    scores = []
    for post_id, emb_norm in cache:
        if code_only_ids is not None and post_id not in code_only_ids:
            continue
        sim = float(np.dot(q, emb_norm))
        scores.append((post_id, sim))

    scores.sort(key=lambda x: x[1], reverse=True)
    return scores[:top_n]


def _get_code_only_ids(conn):
    rows = conn.execute(
        "SELECT id FROM tbc_posts WHERE has_code = 1"
    ).fetchall()
    return {r[0] for r in rows}


def _has_revit_terms(query):
    q_lower = query.lower()
    for term in _REVIT_TERMS:
        if term.lower() in q_lower:
            return True
    return False


async def search_library(
    query: str,
    limit: int = 5,
    code_only: bool = False
) -> list:
    """Search The Building Coder Blog for Revit API tutorials and code examples.

    Performs semantic (embedding-based) search across Jeremy Tammik's blog
    with 2081 posts on Revit API development.

    Args:
        query: Natural language query, e.g. "how to get wall area",
               "FilteredElementCollector wall volume", "transaction rollback"
        limit: Number of top results to return (default 5, max 20)
        code_only: If True, only return posts that contain code snippets

    Returns:
        List of dicts with keys: title, url, excerpt, code_snippet,
        similarity_score, post_num, date. May include execute_revit_code_hint.
    """
    # Guard: DB exists
    if not _CACHE_DB.exists():
        return [{"error": "Blog index not built. Run: python scripts/parse_tbc.py"}]

    # Guard: API key
    api_key = _get_api_key()
    if not api_key:
        return [{"error": "OPENAI_API_KEY not set."}]

    # Guard: dependencies
    try:
        import numpy as np
        from openai import OpenAI
    except ImportError as e:
        return [{"error": "Missing dependency: {}. Run: pip install openai numpy".format(e)}]

    conn = sqlite3.connect(str(_CACHE_DB))

    # Guard: tbc_embeddings table
    try:
        emb_count = conn.execute("SELECT COUNT(*) FROM tbc_embeddings").fetchone()[0]
    except sqlite3.OperationalError:
        conn.close()
        return [{"error": "Embeddings not built. Run: python scripts/build_embeddings.py"}]

    if emb_count == 0:
        conn.close()
        return [{"error": "Embeddings table is empty. Run: python scripts/build_embeddings.py"}]

    # Load embeddings cache
    cache = _load_embeddings(conn)

    # Get code_only filter set
    code_only_ids = _get_code_only_ids(conn) if code_only else None

    # Embed the query
    client = OpenAI(api_key=api_key)
    try:
        resp = client.embeddings.create(
            model="text-embedding-3-small",
            input=[query]
        )
    except Exception as e:
        conn.close()
        return [{"error": "OpenAI embedding failed: {}".format(e)}]

    q_vec = np.array(resp.data[0].embedding, dtype=np.float32)

    # Find top-N by cosine similarity
    top_n = min(max(1, limit), 20)
    top_ids = _cosine_top_n(q_vec, cache, top_n, code_only_ids)

    if not top_ids:
        conn.close()
        return [{"error": "No results found."}]

    # Fetch post data
    id_list = [str(pid) for pid, _ in top_ids]
    placeholders = ",".join(["?" for _ in id_list])
    rows = conn.execute(
        "SELECT id, post_num, title, text, code_snippets, url, date "
        "FROM tbc_posts WHERE id IN ({})".format(placeholders),
        id_list
    ).fetchall()
    conn.close()

    # Build lookup dict
    row_by_id = {r[0]: r for r in rows}

    # Assemble results preserving rank order
    results = []
    for post_id, score in top_ids:
        row = row_by_id.get(post_id)
        if row is None:
            continue
        _, post_num, title, text, code_snippets, url, date = row

        # 200-word excerpt
        words = (text or "").split()
        excerpt = " ".join(words[:200])

        # First code block
        code_snippet = ""
        if code_snippets:
            blocks = code_snippets.split("\n---\n")
            if blocks:
                code_snippet = blocks[0][:800]  # limit size

        result = {
            "title": title or "",
            "url": url or "",
            "excerpt": excerpt,
            "code_snippet": code_snippet,
            "similarity_score": round(score, 4),
            "post_num": post_num,
            "date": date or "",
        }
        results.append(result)

    # Add execute_revit_code hint if query has Revit API terms
    if results and _has_revit_terms(query):
        results.append({
            "execute_revit_code_hint": (
                "These examples can be tested directly in Revit using the "
                "execute_revit_code tool. Copy a code snippet and adapt it "
                "for your current document context."
            )
        })

    return results
