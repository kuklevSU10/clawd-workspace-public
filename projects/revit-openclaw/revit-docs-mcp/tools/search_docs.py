"""
search_docs: Search Revit API documentation on revitapidocs.com and rvtdocs.com.

Uses two search backends:
1. rvtdocs.com - POST search API (richer results with descriptions)
2. revitapidocs.com - Constructor.io autocomplete (fast, good for names)

Results are deduplicated and cached in SQLite (TTL = 7 days).
"""
import httpx
import time
import sys
from urllib.parse import quote
from tools.cache_db import cache_get, cache_set

# Cache TTL: 7 days
_SEARCH_TTL = 7 * 24 * 3600


async def search_docs(query: str, version: str = "2023") -> list[dict]:
    """Search Revit API documentation for classes, methods, properties, etc.

    Args:
        query: Search term (e.g. "FilteredElementCollector", "Wall", "Parameter")
        version: Revit API version year (default "2023")

    Returns:
        List of search results, each with:
        - name: Entity name
        - namespace: .NET namespace
        - summary: Brief description
        - type: Entity type (Class, Method, Property, etc.)
        - slug: URL slug for retrieve_doc
        - url: Full URL to documentation page
    """
    cache_key = f"search:{version}:{query.lower().strip()}"
    cached = cache_get(cache_key, _SEARCH_TTL)
    if cached is not None:
        return cached

    results_rvt = await _search_rvtdocs(query, version)
    results_api = await _search_revitapidocs(query, version)

    # Merge and deduplicate
    all_results = results_rvt + results_api
    deduped = _deduplicate(all_results)

    # Sort: Classes first, then Methods, Properties, etc.
    type_order = ["Class", "Methods", "Properties", "Constructor", "Enumeration"]
    deduped.sort(key=lambda r: (
        type_order.index(r.get("type", "")) if r.get("type", "") in type_order else 99
    ))

    # Limit to top 15
    results = deduped[:15]
    cache_set(cache_key, results)
    return results


async def _search_rvtdocs(query: str, version: str) -> list[dict]:
    """Search via rvtdocs.com POST API."""
    url = "https://rvtdocs.com/search/api/search"
    body = {
        "query": query,
        "current_version": version,
        "include_description": True,
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(url, json=body)
            resp.raise_for_status()
            data = resp.json()

        results = []
        items = data.get("current_version_results", [])
        for item in items[:30]:
            slug = item.get("url", "").strip("/")
            # slug format: "2023/guid" or "/2023/guid"
            if slug.startswith(version + "/"):
                slug = slug[len(version) + 1:]
            name = item.get("title", "")
            ns = (item.get("namespace", "") or "").replace("Namespace: ", "").strip()
            desc = (item.get("description", "") or "").replace("Description: ", "").strip()
            etype = item.get("type", "")
            results.append({
                "name": name,
                "namespace": ns,
                "summary": desc,
                "type": etype,
                "slug": slug,
                "url": f"https://rvtdocs.com/{version}/{slug}",
            })
        return results
    except Exception as exc:
        print(f"[search_docs] rvtdocs.com error: {exc}", file=sys.stderr, flush=True)
        return []


async def _search_revitapidocs(query: str, version: str) -> list[dict]:
    """Search via revitapidocs.com Constructor.io autocomplete API."""
    timestamp = int(time.time() * 1000)
    encoded = quote(query)
    url = (
        f"https://ac.cnstrc.com/autocomplete/{encoded}"
        f"?query={encoded}"
        f"&autocomplete_key=key_yyAC1mb0cTgZTwSo"
        f"&c=ciojs-2.1233.4"
        f"&num_results=20"
        f"&_dt={timestamp}"
    )
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()

        results = []
        products = data.get("sections", {}).get("Products", [])
        for item in products:
            value = item.get("value", "")
            item_data = item.get("data", {})
            slug_raw = item_data.get("url", "")
            # Remove .htm extension for our slug format
            slug = slug_raw.replace(".htm", "")
            etype = _type_from_title(value)
            if etype == "Members":
                continue  # Skip members pages
            results.append({
                "name": value,
                "namespace": "",
                "summary": "",
                "type": etype,
                "slug": slug,
                "url": f"https://rvtdocs.com/{version}/{slug}",
            })
        return results
    except Exception as exc:
        print(f"[search_docs] revitapidocs.com error: {exc}", file=sys.stderr, flush=True)
        return []


def _type_from_title(title: str) -> str:
    """Extract entity type from the title string."""
    known_types = [
        "Class", "Methods", "Properties", "Constructor",
        "Enumeration", "Members", "Structure", "Interface",
        "Delegate", "Event", "Field", "Namespace",
    ]
    parts = title.strip().split()
    if parts:
        last = parts[-1]
        for t in known_types:
            if last == t:
                return t
    return "Unknown"


def _deduplicate(results: list[dict]) -> list[dict]:
    """Deduplicate results by slug, keeping the richest version."""
    seen = {}
    for r in results:
        slug = r.get("slug", "")
        if not slug:
            continue
        if slug not in seen:
            seen[slug] = r
        else:
            # Keep the one with more filled fields
            existing = seen[slug]
            empty_new = sum(1 for v in r.values() if not v)
            empty_old = sum(1 for v in existing.values() if not v)
            if empty_new < empty_old:
                seen[slug] = r
    return list(seen.values())
