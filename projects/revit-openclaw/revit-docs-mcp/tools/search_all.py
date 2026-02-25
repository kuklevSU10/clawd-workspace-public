"""
search_all: Unified search across all knowledge sources in parallel.

Queries three sources simultaneously:
  - docs: Revit API documentation
  - encyclopedias: construction encyclopedias
  - library: The Building Coder Blog examples

Returns results from all sources plus a best_source recommendation.
"""
import asyncio


# Keyword sets for best_source routing
_LIBRARY_KEYWORDS = {
    "как", "пример", "код", "code", "example", "how to", "howto",
    "snippet", "sample", "tutorial", "практик", "implement",
    "filteredElementCollector", "FilteredElementCollector",
    "Transaction", "IExternalCommand", "pyrevit",
}
_ENCYCLOPEDIA_KEYWORDS = {
    "норма", "расценка", "кладка", "бетон", "кирпич", "раствор",
    "арматур", "перекрытие", "фундамент", "стена", "снип", "гост",
    "смета", "норматив", "состав", "технология строительств",
}


def _pick_best_source(query):
    """Determine the most relevant source for the query."""
    q_lower = query.lower()
    for kw in _LIBRARY_KEYWORDS:
        if kw.lower() in q_lower:
            return "library"
    for kw in _ENCYCLOPEDIA_KEYWORDS:
        if kw in q_lower:
            return "encyclopedias"
    return "docs"


async def search_all(query: str, limit: int = 3) -> dict:
    """Search all knowledge sources in parallel and return combined results.

    Queries Revit API docs, construction encyclopedias, and Building Coder
    Blog simultaneously, returning top results from each source.

    Args:
        query: Natural language search query
        limit: Number of results per source (default 3, max 10)

    Returns:
        Dict with keys: docs, encyclopedias, library, best_source, query.
        best_source is a recommendation based on query content:
          - "library" if query contains code/example/how-to terms
          - "encyclopedias" if query contains construction norms/materials
          - "docs" otherwise (API reference questions)
    """
    from tools.search_docs import search_docs
    from tools.search_encyclopedias import search_encyclopedias
    from tools.search_library import search_library

    n = min(max(1, limit), 10)

    # Run all three searches in parallel (each with its own signature)
    docs_task = asyncio.create_task(_safe_search_docs(search_docs, query))
    enc_task = asyncio.create_task(_safe_search_enc(search_encyclopedias, query, n))
    lib_task = asyncio.create_task(_safe_search_lib(search_library, query, n))

    docs_results, enc_results, lib_results = await asyncio.gather(
        docs_task, enc_task, lib_task
    )

    best = _pick_best_source(query)

    return {
        "query": query,
        "best_source": best,
        "docs": docs_results,
        "encyclopedias": enc_results,
        "library": lib_results,
    }


async def _safe_search_docs(fn, query):
    """Call search_docs safely."""
    try:
        result = await fn(query=query)
        return result if isinstance(result, list) else []
    except Exception as e:
        return [{"error": str(e)}]


async def _safe_search_enc(fn, query, top_k):
    """Call search_encyclopedias safely."""
    try:
        result = await fn(query=query, top_k=top_k)
        return result if isinstance(result, list) else []
    except Exception as e:
        return [{"error": str(e)}]


async def _safe_search_lib(fn, query, limit):
    """Call search_library safely."""
    try:
        result = await fn(query=query, limit=limit)
        return result if isinstance(result, list) else []
    except Exception as e:
        return [{"error": str(e)}]
