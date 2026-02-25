"""
search_api_full: Full Revit API search across 36,641 members
(Methods, Properties, Fields, Types, Events) from official RevitAPI.xml.

Source: C:/Program Files/Autodesk/Revit 2023/RevitAPI.xml + RevitAPIUI.xml + RevitAPIIFC.xml
Index: cache/docs.db -> revit_api_members table (FTS5)
"""
import sqlite3
from pathlib import Path

_HERE = Path(__file__).parent.parent
CACHE_DB = _HERE / "cache" / "docs.db"

BASE_URL = "https://www.revitapidocs.com/2023/{}.htm"


def _get_conn():
    conn = sqlite3.connect(str(CACHE_DB))
    conn.row_factory = sqlite3.Row
    return conn


async def search_api_full(
    query: str,
    member_type: str = "all",
    namespace: str = "",
    limit: int = 10,
) -> list[dict]:
    """Search full Revit API: 36,641 members from official RevitAPI.xml.

    Much richer than search_sdk: includes all Methods, Properties, Fields,
    Events with official descriptions and parameter docs.

    Args:
        query: Search term. e.g. "GetWidth", "Transaction", "BuiltInParameter WALL"
        member_type: Filter by "all" | "Method" | "Property" | "Field" | "Type" | "Event"
        namespace: Filter by namespace prefix. e.g. "Autodesk.Revit.DB"
        limit: Max results (default 10, max 50)

    Returns:
        List of dicts with: name, full_name, type, namespace, summary,
        params, returns, remarks, source, url
    """
    if not CACHE_DB.exists():
        return [{"error": "cache/docs.db not found. Run tools/index_revit_xml.py first."}]

    limit = min(int(limit), 50)
    query = query.strip()
    if not query:
        return [{"error": "query cannot be empty"}]

    try:
        conn = _get_conn()

        # Check table exists
        has_table = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='revit_api_members'"
        ).fetchone()
        if not has_table:
            conn.close()
            return [{"error": "revit_api_members table not found. Run index_revit_xml.py first."}]

        results = []

        # Strategy 1: exact short_name match (highest priority)
        q1 = "SELECT * FROM revit_api_members WHERE short_name = ?"
        params1 = [query]
        if member_type != "all":
            q1 += " AND member_type = ?"
            params1.append(member_type)
        if namespace:
            q1 += " AND namespace LIKE ?"
            params1.append(namespace + "%")
        q1 += " LIMIT ?"
        params1.append(limit)

        for row in conn.execute(q1, params1).fetchall():
            results.append(_row_to_dict(row, score=1.0))

        # Strategy 2: FTS5 full-text search
        if len(results) < limit:
            remaining = limit - len(results)
            existing_ids = {r["_id"] for r in results}

            # Build FTS query - escape special chars
            fts_query = " ".join(
                '"' + w.replace('"', '') + '"'
                for w in query.split()
                if w
            )
            try:
                q2 = """
                    SELECT m.* FROM revit_api_fts f
                    JOIN revit_api_members m ON m.id = f.rowid
                    WHERE revit_api_fts MATCH ?
                """
                params2 = [fts_query]
                if member_type != "all":
                    q2 += " AND m.member_type = ?"
                    params2.append(member_type)
                if namespace:
                    q2 += " AND m.namespace LIKE ?"
                    params2.append(namespace + "%")
                q2 += " LIMIT ?"
                params2.append(remaining * 3)

                for row in conn.execute(q2, params2).fetchall():
                    if row["id"] not in existing_ids:
                        results.append(_row_to_dict(row, score=0.8))
                        existing_ids.add(row["id"])
                        if len(results) >= limit:
                            break
            except Exception:
                pass

        # Strategy 3: LIKE fallback
        if len(results) < limit:
            remaining = limit - len(results)
            existing_ids = {r["_id"] for r in results}
            like = "%" + query.replace("%", "") + "%"

            q3 = """
                SELECT * FROM revit_api_members
                WHERE (short_name LIKE ? OR summary LIKE ? OR full_name LIKE ?)
            """
            params3 = [like, like, like]
            if member_type != "all":
                q3 += " AND member_type = ?"
                params3.append(member_type)
            if namespace:
                q3 += " AND namespace LIKE ?"
                params3.append(namespace + "%")
            q3 += " ORDER BY short_name LIMIT ?"
            params3.append(remaining * 2)

            for row in conn.execute(q3, params3).fetchall():
                if row["id"] not in existing_ids:
                    results.append(_row_to_dict(row, score=0.5))
                    existing_ids.add(row["id"])
                    if len(results) >= limit:
                        break

        conn.close()

        if not results:
            return [{"message": f"No results found for '{query}'", "query": query}]

        return results[:limit]

    except Exception as e:
        return [{"error": str(e), "query": query}]


async def get_api_member(full_name: str) -> dict:
    """Get full details of a specific Revit API member by full qualified name.

    Args:
        full_name: e.g. "Autodesk.Revit.DB.FilteredElementCollector"
                   or "Autodesk.Revit.DB.Wall.Width"

    Returns:
        Full member info with summary, params, returns, remarks, url
    """
    if not CACHE_DB.exists():
        return {"error": "cache/docs.db not found"}

    try:
        conn = _get_conn()
        row = conn.execute(
            "SELECT * FROM revit_api_members WHERE full_name = ? OR short_name = ? LIMIT 1",
            [full_name, full_name]
        ).fetchone()
        conn.close()

        if not row:
            return {"error": f"Member not found: {full_name}"}

        return _row_to_dict(row, score=1.0)

    except Exception as e:
        return {"error": str(e)}


def _row_to_dict(row, score: float) -> dict:
    return {
        "_id": row["id"],
        "name": row["short_name"],
        "full_name": row["full_name"],
        "type": row["member_type"],
        "namespace": row["namespace"],
        "summary": row["summary"] or "",
        "params": row["params"] or "",
        "returns": row["returns"] or "",
        "remarks": row["remarks"] or "",
        "source": row["source"],
        "url": row["url"] or "",
        "_score": score,
    }
