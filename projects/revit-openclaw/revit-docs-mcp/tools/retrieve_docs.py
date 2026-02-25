"""
retrieve_docs: Batch retrieve multiple Revit API documentation pages.

Parallel requests with semaphore (max 3 concurrent) and rate limiting (1 req/sec).
"""
import asyncio
import sys
from tools.retrieve_doc import retrieve_doc

# Concurrency limit
_MAX_CONCURRENT = 3
# Rate limit: minimum seconds between requests
_RATE_LIMIT_SEC = 1.0


async def retrieve_docs(slugs: list[str], version: str = "2023") -> list[dict]:
    """Batch retrieve documentation for multiple Revit API entities.

    Args:
        slugs: List of URL slugs from search_docs results.
        version: Revit API version year (default "2023").

    Returns:
        List of documentation dicts (same format as retrieve_doc).
        Failed retrievals include an "error" field.
    """
    if not slugs:
        return []

    if len(slugs) > 20:
        return [{"error": "Too many slugs. Maximum 20 per request."}]

    semaphore = asyncio.Semaphore(_MAX_CONCURRENT)
    results = [None] * len(slugs)

    async def _fetch_one(index: int, slug: str):
        async with semaphore:
            try:
                doc = await retrieve_doc(slug, version)
                results[index] = doc
            except Exception as exc:
                print(
                    f"[retrieve_docs] Error for slug {slug}: {exc}",
                    file=sys.stderr,
                    flush=True,
                )
                results[index] = {
                    "error": str(exc),
                    "slug": slug,
                }
            # Rate limiting
            await asyncio.sleep(_RATE_LIMIT_SEC)

    tasks = [_fetch_one(i, slug) for i, slug in enumerate(slugs)]
    await asyncio.gather(*tasks)

    return [r for r in results if r is not None]
