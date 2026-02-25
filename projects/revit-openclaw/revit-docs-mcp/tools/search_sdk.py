"""
search_sdk: Dual-backend Revit SDK search.

Backend 1 — revit-api skill (local, fast):
    Reads api_index.json → searches 2724 Revit API types (classes, enums, etc.)

Backend 2 — tbc_blog index (cache/docs.db):
    Keyword search across 2081 Building Coder Blog posts with code snippets.

Returns unified list of dicts:
    [{type, name, description, code_example, url, relevance}]
"""
import json
import sqlite3
from pathlib import Path

# ── Paths ────────────────────────────────────────────────────────────────────
SKILL_DIR = Path(r"C:\Users\kuklev.d.s\.agents\skills\revit-api")
INDEX_PATH = SKILL_DIR / "data" / "api_index.json"

_HERE = Path(__file__).parent.parent
CACHE_DB = _HERE / "cache" / "docs.db"

# ── Index cache ───────────────────────────────────────────────────────────────
_INDEX_CACHE: dict | None = None


def _load_index() -> dict | None:
    global _INDEX_CACHE
    if _INDEX_CACHE is None:
        if not INDEX_PATH.exists():
            return None
        with open(INDEX_PATH, encoding="utf-8") as f:
            _INDEX_CACHE = json.load(f)
    return _INDEX_CACHE


# -- Backend 1: revit-api skill -----------------------------------------------

def _search_api_types(query: str, limit: int) -> list[dict]:
    index = _load_index()
    if not index:
        return []

    kw = query.lower().strip()
    keywords = kw.split()
    primary = keywords[0] if keywords else kw

    results = []
    for fqn, info in index.get("types", {}).items():
        name_lower = info["name"].lower()
        fqn_lower = fqn.lower()
        desc_lower = info.get("description", "").lower()

        score = 0.0
        if primary == name_lower:
            score = 1.0
        elif primary == fqn_lower:
            score = 0.95
        elif name_lower.startswith(primary):
            score = 0.85
        elif primary in name_lower:
            score = 0.70
        elif primary in fqn_lower:
            score = 0.55
        elif primary in desc_lower:
            score = 0.30

        # Boost for additional keyword hits
        if score > 0 and len(keywords) > 1:
            for kw2 in keywords[1:]:
                if kw2 in name_lower or kw2 in desc_lower:
                    score = min(1.0, score + 0.05)

        if score > 0:
            members = info.get("members", {})
            total = (
                len(members.get("properties", []))
                + len(members.get("methods", []))
                + len(members.get("events", []))
            )
            ns = info.get("namespace", "")
            slug = fqn.replace(".", "-")
            results.append({
                "type": "api_class",
                "name": info["name"],
                "description": info.get("description", ""),
                "code_example": None,
                "url": f"https://www.revitapidocs.com/2026/{slug}.htm",
                "relevance": round(score, 3),
                "_kind": info.get("kind", ""),
                "_namespace": ns,
                "_full_name": fqn,
                "_members_count": total,
            })

    results.sort(key=lambda x: (-x["relevance"], x["name"]))
    return results[:limit]


# -- Backend 2: tbc_blog keyword search ----------------------------------------

def _search_tbc_posts(query: str, limit: int) -> list[dict]:
    # Keyword search in Building Coder Blog posts (cache/docs.db).
    if not CACHE_DB.exists():
        return []

    kw_lower = query.lower().strip()
    keywords = kw_lower.split()
    if not keywords:
        return []

    try:
        conn = sqlite3.connect(str(CACHE_DB))
        rows = conn.execute(
            "SELECT id, post_num, title, text, code_snippets, url, has_code, date "
            "FROM tbc_posts"
        ).fetchall()
        conn.close()
    except Exception:
        return []

    results = []
    for row in rows:
        rid, post_num, title, text, code_snippets, url, has_code, date = row
        if not title:
            continue

        title_lower = title.lower()
        text_lower = (text or "").lower()

        score = 0.0
        for kw in keywords:
            if kw in title_lower:
                score += 0.5
            if kw in text_lower:
                score += 0.2

        if score < 0.2:
            continue

        if has_code:
            score += 0.1

        code_example = None
        if code_snippets:
            parts = code_snippets.split("---")
            for part in parts:
                stripped = part.strip()
                if len(stripped) > 50:
                    code_example = stripped[:500]
                    break

        excerpt = ""
        if text:
            for kw in keywords:
                idx = text_lower.find(kw)
                if idx >= 0:
                    start = max(0, idx - 60)
                    end = min(len(text), idx + 200)
                    excerpt = "..." + text[start:end].strip() + "..."
                    break

        results.append({
            "type": "tbc_post",
            "name": title,
            "description": excerpt,
            "code_example": code_example,
            "url": url or "",
            "relevance": round(score, 3),
            "_post_num": post_num,
            "_date": date or "",
        })

    results.sort(key=lambda x: (-x["relevance"], x["_post_num"]))
    return results[:limit]


# -- Backend 2: tbc_blog FTS keyword search -----------------------------------

def _search_tbc(query: str, limit: int, code_only: bool = True) -> list:
    if not CACHE_DB.exists():
        return []
    try:
        conn = sqlite3.connect(str(CACHE_DB))
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='tbc_posts'")
        if not cur.fetchone():
            return []
        like = "%" + query.replace("%", "") + "%"
        q = ("SELECT post_num, title, text, code_snippets, url FROM tbc_posts "
             "WHERE (title LIKE ? OR text LIKE ? OR code_snippets LIKE ?)")
        params = [like, like, like]
        if code_only:
            q += " AND has_code = 1"
        q += " LIMIT ?"
        params.append(limit)
        rows = cur.execute(q, params).fetchall()
        conn.close()
        results = []
        for row in rows:
            post_num, title, text, code_snip, url = row
            excerpt = (text or "")[:300]
            results.append({
                "type": "tbc_post",
                "name": title or "Post " + str(post_num),
                "description": excerpt,
                "code_example": (code_snip or "")[:600] if code_snip else None,
                "url": url or "",
                "relevance": 0.5,
            })
        return results
    except Exception:
        return []


# -- Public tools -------------------------------------------------------------

async def search_sdk(query: str, limit: int = 5, search_type: str = "all") -> list:
    """Search Revit SDK: API classes (revit-api skill) + code examples (tbc_blog).

    search_type: 'all' or 'api' or 'examples'
    Returns list of dicts: type, name, description, code_example, url, relevance
    """
    results = []

    if search_type in ("all", "api"):
        api_results = _search_api_types(query, limit)
        results.extend(api_results)

    if search_type in ("all", "examples"):
        tbc_results = _search_tbc(query, max(3, limit - len(results)))
        results.extend(tbc_results)

    if not results:
        return [{"error": "No results found. revit-api index or tbc_blog may be missing.",
                 "query": query}]
    return results[:limit]


async def retrieve_sdk_type(type_name: str) -> dict:
    """Get full details (members) of a Revit API type by name or FQN."""
    index = _load_index()
    if not index:
        return {"error": "revit-api index not found at " + str(INDEX_PATH)}

    name_lower = type_name.lower().strip()
    best_fqn = None
    best_info = None
    best_score = -1.0

    for fqn, info in index.get("types", {}).items():
        n = info["name"].lower()
        if n == name_lower or fqn.lower() == name_lower:
            best_fqn, best_info = fqn, info
            best_score = 1.0
            break
        score = len(name_lower) / max(len(n), 1) if n.startswith(name_lower) else 0.0
        if score > best_score:
            best_fqn, best_info, best_score = fqn, info, score

    if not best_fqn:
        return {"error": "Type not found: " + type_name}

    members = best_info.get("members", {})
    slug = best_fqn.replace(".", "-")
    return {
        "full_name": best_fqn,
        "kind": best_info.get("kind", ""),
        "namespace": best_info.get("namespace", ""),
        "description": best_info.get("description", ""),
        "methods": members.get("methods", [])[:20],
        "properties": members.get("properties", [])[:20],
        "events": members.get("events", [])[:10],
        "url": "https://www.revitapidocs.com/2026/" + slug + ".htm",
    }


# -- Main API -----------------------------------------------------------------

async def search_sdk(
    query: str,
    limit: int = 5,
    search_type: str = "all",
) -> list[dict]:
    """Search Revit SDK: classes/enums from revit-api skill + code examples from tbc_blog.

    Dual-backend search:
    - revit-api skill: local index of 2724 Revit API types (classes, enums, interfaces)
    - tbc_blog: 2081 Building Coder Blog posts with code examples (keyword search)

    Args:
        query: Search keyword or phrase.
               e.g. "FilteredElementCollector", "Transaction commit rollback"
        limit: Max results per backend (default 5, max 20)
        search_type: "all" | "api" (API types only) | "blog" (TBC posts only)

    Returns:
        List of dicts. Each has:
          type         - "api_class" or "tbc_post"
          name         - Class name or blog post title
          description  - Brief description or relevant excerpt
          code_example - Code snippet (tbc posts) or None (api types)
          url          - Documentation URL
          relevance    - Float 0.0-1.0
    """
    limit = min(max(1, limit), 20)
    api_results = []
    tbc_results = []

    if search_type in ("all", "api"):
        try:
            api_results = _search_api_types(query, limit)
        except Exception as e:
            api_results = [{"error": f"revit-api skill failed: {e}"}]

    if search_type in ("all", "blog"):
        try:
            tbc_results = _search_tbc_posts(query, limit)
        except Exception as e:
            tbc_results = [{"error": f"tbc_blog search failed: {e}"}]

    # Error handling: both backends failed
    has_api = any("error" not in r for r in api_results)
    has_tbc = any("error" not in r for r in tbc_results)

    if not has_api and not has_tbc:
        return [{"error": "SDK search requires either revit-api skill or tbc_blog index. "
                          "revit-api: check INDEX_PATH. tbc_blog: run scripts/parse_tbc.py"}]

    # API types first, then TBC code examples
    merged = [r for r in api_results if "error" not in r]
    merged += [r for r in tbc_results if "error" not in r]
    return merged


async def retrieve_sdk_type(type_name: str) -> dict:
    """Retrieve full members of a Revit API type (class/enum/interface).

    Args:
        type_name: Type name or fully qualified name
                   e.g. "FilteredElementCollector" or
                   "Autodesk.Revit.DB.FilteredElementCollector"

    Returns:
        Dict with name, namespace, kind, description, signature,
        properties, methods, events (member lists).
    """
    index = _load_index()
    if not index:
        return {"error": "revit-api index not found", "hint": f"Expected: {INDEX_PATH}"}

    types = index.get("types", {})
    tn_lower = type_name.lower()
    info = None
    fqn = None

    if type_name in types:
        fqn, info = type_name, types[type_name]
    else:
        for key, val in types.items():
            if key.lower() == tn_lower:
                fqn, info = key, val
                break
        if not info:
            for key, val in types.items():
                if val["name"].lower() == tn_lower:
                    fqn, info = key, val
                    break
        if not info:
            best = None
            for key, val in types.items():
                if tn_lower in val["name"].lower():
                    if best is None or len(val["name"]) < len(best[1]["name"]):
                        best = (key, val)
            if best:
                fqn, info = best

    if not info:
        return {
            "error": f"Type not found: {type_name}",
            "hint": "Use search_sdk to find the correct type name",
        }

    members = info.get("members", {})
    return {
        "name": info["name"],
        "full_name": fqn,
        "namespace": info["namespace"],
        "kind": info.get("kind", ""),
        "description": info.get("description", ""),
        "signature": info.get("signature", ""),
        "properties": members.get("properties", []),
        "methods": members.get("methods", []),
        "events": members.get("events", []),
    }
