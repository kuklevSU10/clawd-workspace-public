"""
retrieve_doc: Retrieve a single Revit API documentation page.

Fetches from rvtdocs.com (preferred, cleaner HTML) or falls back to
revitapidocs.com. Parses HTML into structured data.

Cached in SQLite (TTL = 30 days).
"""
import httpx
import sys
from bs4 import BeautifulSoup
from tools.cache_db import cache_get, cache_set

# Cache TTL: 30 days
_DOC_TTL = 30 * 24 * 3600


async def retrieve_doc(slug: str, version: str = "2023") -> dict:
    """Retrieve full documentation for a Revit API entity.

    Args:
        slug: URL slug from search_docs (e.g. "263cf06b-98be-6f91-c4da-fb47d01688f3")
        version: Revit API version year (default "2023")

    Returns:
        Dict with:
        - name: Entity name (e.g. "FilteredElementCollector Class")
        - namespace: .NET namespace
        - type: Entity type
        - summary: Description text
        - members: List of {name, summary} for class members
        - remarks: Remarks text
        - syntax: Code syntax examples
        - hierarchy: Inheritance hierarchy
        - url: Source URL
    """
    # Clean slug
    slug = slug.strip().strip("/")
    if slug.endswith(".htm"):
        slug = slug[:-4]
    # Remove version prefix if present
    if slug.startswith(version + "/"):
        slug = slug[len(version) + 1:]

    cache_key = f"doc:{version}:{slug}"
    cached = cache_get(cache_key, _DOC_TTL)
    if cached is not None:
        return cached

    # Try rvtdocs.com first (cleaner HTML), then revitapidocs.com
    doc = await _fetch_rvtdocs(slug, version)
    if doc is None:
        doc = await _fetch_revitapidocs(slug, version)
    if doc is None:
        return {
            "error": f"Could not retrieve documentation for slug: {slug}",
            "url": f"https://rvtdocs.com/{version}/{slug}",
        }

    cache_set(cache_key, doc)
    return doc


async def _fetch_rvtdocs(slug: str, version: str) -> dict | None:
    """Fetch and parse from rvtdocs.com."""
    url = f"https://rvtdocs.com/{version}/{slug}"
    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            resp = await client.get(url)
            if resp.status_code != 200:
                return None
            html = resp.text
        return _parse_rvtdocs_html(html, url)
    except Exception as exc:
        print(f"[retrieve_doc] rvtdocs.com error: {exc}", file=sys.stderr, flush=True)
        return None


async def _fetch_revitapidocs(slug: str, version: str) -> dict | None:
    """Fetch and parse from revitapidocs.com."""
    url = f"https://www.revitapidocs.com/{version}/{slug}.htm"
    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            resp = await client.get(url)
            if resp.status_code != 200:
                return None
            html = resp.text
        return _parse_revitapidocs_html(html, url)
    except Exception as exc:
        print(f"[retrieve_doc] revitapidocs.com error: {exc}", file=sys.stderr, flush=True)
        return None


def _parse_rvtdocs_html(html: str, url: str) -> dict:
    """Parse rvtdocs.com HTML into structured documentation."""
    soup = BeautifulSoup(html, "lxml")

    result = {
        "name": "",
        "namespace": "",
        "type": "",
        "summary": "",
        "members": [],
        "remarks": "",
        "syntax": [],
        "hierarchy": "",
        "url": url,
    }

    # Title (h1)
    h1 = soup.find("h1")
    if h1:
        result["name"] = h1.get_text(strip=True)

    # Namespace
    ns_el = soup.find(class_="card-namespace")
    if ns_el:
        text = ns_el.get_text(strip=True)
        result["namespace"] = text.replace("Namespace:", "").strip()

    # Type badge
    badge = soup.find(class_="bg-gray-200")
    if badge:
        result["type"] = badge.get_text(strip=True)

    # Description
    desc_el = soup.find(class_="card-description")
    if desc_el:
        text = desc_el.get_text(separator=" ", strip=True)
        text = text.replace("Description:", "").strip()
        result["summary"] = text

    # Remarks
    remarks_el = soup.find(class_="card-remarks")
    if remarks_el:
        text = remarks_el.get_text(separator=" ", strip=True)
        text = text.replace("Remarks:", "").strip()
        result["remarks"] = text

    # Syntax (code snippets)
    code_snippets = soup.find_all(class_="code-snippet")
    for snippet in code_snippets:
        code_el = snippet.find("code")
        if code_el:
            result["syntax"].append(code_el.get_text(strip=True))

    # Tables (members, parameters, etc.)
    tables = soup.find_all("table")
    for table in tables:
        rows = table.find_all("tr")
        for row in rows:
            cells = row.find_all(["td", "th"])
            if len(cells) >= 2:
                member_name = cells[0].get_text(strip=True)
                member_desc = cells[1].get_text(strip=True)
                if member_name and member_name not in ("Name", "Description"):
                    result["members"].append({
                        "name": member_name,
                        "summary": member_desc,
                    })

    # Hierarchy
    hierarchy_el = soup.find(class_="hierarchy")
    if hierarchy_el:
        result["hierarchy"] = hierarchy_el.get_text(separator=" > ", strip=True)

    return result


def _parse_revitapidocs_html(html: str, url: str) -> dict:
    """Parse revitapidocs.com HTML into structured documentation."""
    soup = BeautifulSoup(html, "lxml")

    result = {
        "name": "",
        "namespace": "",
        "type": "",
        "summary": "",
        "members": [],
        "remarks": "",
        "syntax": [],
        "hierarchy": "",
        "url": url,
    }

    # Title
    title_tag = soup.find("title")
    if title_tag:
        result["name"] = title_tag.get_text(strip=True)

    # Find the main content area
    # revitapidocs uses Sandcastle-style HTML

    # Summary - first paragraph or div after title
    summary_div = soup.find("div", class_="summary")
    if summary_div:
        result["summary"] = summary_div.get_text(separator=" ", strip=True)
    else:
        # Fallback: look for first real paragraph
        for p in soup.find_all("p"):
            text = p.get_text(strip=True)
            if text and len(text) > 20:
                result["summary"] = text
                break

    # Namespace
    for el in soup.find_all(string=lambda s: s and "Namespace:" in str(s)):
        text = str(el).strip()
        if "Namespace:" in text:
            ns = text.split("Namespace:")[-1].strip()
            result["namespace"] = ns.split("\n")[0].strip()
            break

    # Remarks
    remarks_heading = soup.find(string=lambda s: s and s.strip() == "Remarks")
    if remarks_heading:
        parent = remarks_heading.parent
        if parent:
            next_el = parent.find_next_sibling()
            if next_el:
                result["remarks"] = next_el.get_text(separator=" ", strip=True)

    # Syntax
    for pre in soup.find_all("pre"):
        code = pre.get_text(strip=True)
        if code:
            result["syntax"].append(code)

    # Inheritance
    for el in soup.find_all(string=lambda s: s and "Inheritance" in str(s)):
        parent = el.parent
        if parent:
            result["hierarchy"] = parent.get_text(separator=" > ", strip=True)
            break

    return result
