#!/usr/bin/env python3
"""
Sync Notebooks from NotebookLM Account

Fetches all notebooks from the user's NotebookLM account
and adds them to the local library with real descriptions.
"""

import json
import time
import argparse
import sys
from pathlib import Path
from typing import List, Dict, Optional

from patchright.sync_api import sync_playwright, Page

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from config import LIBRARY_FILE, DATA_DIR
from browser_utils import BrowserFactory


def get_notebook_description(page: Page, url: str, timeout: int = 30) -> str:
    """
    Navigate to a notebook and extract its description/summary.

    Args:
        page: Browser page
        url: Notebook URL
        timeout: Page load timeout

    Returns:
        Description string or empty if not found
    """
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=timeout * 1000)
        time.sleep(2)  # Wait for content to load

        # Try multiple selectors for notebook description/sources summary
        selectors = [
            # Sources panel description
            '.sources-panel .description',
            '.source-list-container .summary',
            # Notebook overview/summary
            '[data-notebook-summary]',
            '.notebook-summary',
            '.notebook-description',
            # Source cards with descriptions
            '.source-card .source-description',
            '.source-item .description',
            # General content areas
            '.sources-section .content',
            '[aria-label*="source"] .description',
        ]

        descriptions = []

        for selector in selectors:
            elements = page.query_selector_all(selector)
            for el in elements:
                text = el.inner_text().strip()
                if text and len(text) > 10:
                    descriptions.append(text)

        # If no specific description found, try to get source titles
        if not descriptions:
            # Get source titles as fallback
            source_selectors = [
                '.source-card .title',
                '.source-item .name',
                '.source-title',
                '[data-source-title]',
            ]
            source_titles = []
            for selector in source_selectors:
                elements = page.query_selector_all(selector)
                for el in elements:
                    text = el.inner_text().strip()
                    if text:
                        source_titles.append(text)

            if source_titles:
                descriptions.append(f"Sources: {', '.join(source_titles[:5])}")

        # Combine descriptions (limit length)
        combined = " | ".join(descriptions)
        return combined[:500] if combined else ""

    except Exception as e:
        print(f"    Error getting description: {e}")
        return ""


def sync_notebooks(
    headless: bool = True,
    timeout: int = 30,
    fetch_descriptions: bool = True
) -> List[Dict]:
    """
    Fetch all notebooks from NotebookLM account.

    Args:
        headless: Run browser in headless mode
        timeout: Page load timeout in seconds
        fetch_descriptions: Whether to fetch description from each notebook

    Returns:
        List of notebook dicts with 'name', 'url', and 'description'
    """
    print("Syncing notebooks from NotebookLM...")

    playwright = None
    context = None
    notebooks = []

    try:
        playwright = sync_playwright().start()

        # Launch browser with saved auth
        context = BrowserFactory.launch_persistent_context(
            playwright,
            headless=headless
        )

        # Use existing page if available (prevent multiple tabs)
        if context.pages:
            page = context.pages[0]
            print(f"  Reusing existing page: {page.url}")
        else:
            page = context.new_page()

        # Go to NotebookLM main page
        print("  Opening NotebookLM...")
        try:
            page.goto("https://notebooklm.google.com", wait_until="domcontentloaded", timeout=timeout * 1000)
        except Exception as e:
            print(f"  ⚠️ Warning: Goto timeout or error: {e}")

        # Wait for page to load and stabilize
        time.sleep(5)
        
        # Debug: Print where we actually are
        print(f"  Debug: Current URL: {page.url}")
        print(f"  Debug: Page Title: {page.title()}")
        print(f"  Debug: Page Content Length: {len(page.content())} chars")

        # Check if we're on the main page (not login)
        if "accounts.google.com" in page.url or "Sign in" in page.title():
            print("  Error: Not authenticated. Run auth_manager.py setup first.")
            return []

        # Wait for notebooks to load
        print("  Waiting for notebooks to load...")
        time.sleep(2)

        seen_urls = set()
        notebook_list = []

        # Legacy UI: direct notebook links
        link_elements = page.query_selector_all('a[href*="/notebook/"]')
        if link_elements:
            print(f"  Found {len(link_elements)} direct notebook links")
            for el in link_elements:
                try:
                    href = el.get_attribute("href")
                    if not href:
                        continue
                    url = f"https://notebooklm.google.com{href}" if href.startswith("/") else href
                    if "/notebook/" not in url or url in seen_urls:
                        continue
                    seen_urls.add(url)
                    name = (el.inner_text() or "").strip() or f"Notebook {url.split('/notebook/')[-1][:8]}..."
                    notebook_list.append({
                        "name": " ".join(name.split())[:100],
                        "url": url,
                        "description": ""
                    })
                except Exception as e:
                    print(f"    Error parsing legacy link: {e}")

        # New UI: project cards with ids like project-<uuid>-title
        if not notebook_list:
            print("  Direct links not found, extracting notebooks from project cards...")
            card_notebooks = page.evaluate(
                """() => {
                    const rows = [];
                    const titles = Array.from(document.querySelectorAll('span[id^="project-"][id$="-title"]'));
                    for (const t of titles) {
                        const id = t.id || '';
                        const match = id.match(/^project-([a-f0-9-]{20,})-title$/i);
                        if (!match) continue;
                        const projectId = match[1];

                        const card = t.closest('.featured-project, .project-button, .project-button-card, mat-card');
                        const classBlob = ((card && card.className) ? String(card.className) : '').toLowerCase();
                        // Skip marketing/recommended cards
                        if (classBlob.includes('featured-project')) continue;

                        const name = (t.innerText || '').trim();
                        if (!name) continue;

                        rows.push({
                            name,
                            url: `https://notebooklm.google.com/notebook/${projectId}`
                        });
                    }
                    return rows;
                }"""
            )

            for nb in card_notebooks:
                url = nb.get("url", "")
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)
                name = " ".join((nb.get("name", "") or "").split())[:100]
                if not name:
                    notebook_id = url.split("/notebook/")[-1].split("?")[0]
                    name = f"Notebook {notebook_id[:8]}..."
                notebook_list.append({
                    "name": name,
                    "url": url,
                    "description": ""
                })

        if not notebook_list:
            print("  [*] No notebook elements found after all attempts.")
            try:
                with open("debug_page_dump.html", "w", encoding="utf-8") as f:
                    f.write(page.content())
                print("  [*] Saved page dump to debug_page_dump.html")
            except Exception:
                pass
            return []

        for nb in notebook_list:
            print(f"    Found: {nb['name']}")

        # Fetch descriptions from each notebook
        if fetch_descriptions and notebook_list:
            print(f"\n  Fetching descriptions from {len(notebook_list)} notebooks...")
            for i, nb in enumerate(notebook_list, 1):
                print(f"    [{i}/{len(notebook_list)}] {nb['name']}...")
                description = get_notebook_description(page, nb['url'], timeout)
                nb['description'] = description
                if description:
                    print(f"      Got: {description[:60]}...")
                else:
                    print(f"      No description found")
                time.sleep(1)  # Small delay between requests

        notebooks = notebook_list
        print(f"\n  Total notebooks synced: {len(notebooks)}")
        return notebooks

    except Exception as e:
        print(f"  Error: {e}")
        return []

    finally:
        if context:
            try:
                context.close()
            except:
                pass
        if playwright:
            try:
                playwright.stop()
            except:
                pass


def save_to_library(notebooks: List[Dict], library_path: Path = LIBRARY_FILE) -> int:
    """
    Save notebooks to library, merging with existing.

    Args:
        notebooks: List of notebook dicts
        library_path: Path to library.json

    Returns:
        Number of new notebooks added
    """
    # Ensure directory exists
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Load existing library
    if library_path.exists():
        with open(library_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {"notebooks": []}

    existing = {nb.get("url"): nb for nb in data.get("notebooks", [])}

    # Add/update notebooks
    added = 0
    updated = 0
    for nb in notebooks:
        url = nb["url"]
        if url not in existing:
            data["notebooks"].append({
                "name": nb["name"],
                "url": nb["url"],
                "topics": [],
                "description": nb.get("description", "")
            })
            added += 1
        else:
            # Update description if we got a new one
            if nb.get("description") and not existing[url].get("description"):
                existing[url]["description"] = nb["description"]
                updated += 1

    # Save
    with open(library_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"Added {added} new notebooks, updated {updated} descriptions")
    return added


def main():
    parser = argparse.ArgumentParser(description="Sync notebooks from NotebookLM")
    parser.add_argument("--headless", action="store_true", default=True,
                        help="Run in headless mode (default: True)")
    parser.add_argument("--visible", action="store_true",
                        help="Run with visible browser")
    parser.add_argument("--timeout", type=int, default=30,
                        help="Page load timeout in seconds")
    parser.add_argument("--no-descriptions", action="store_true",
                        help="Skip fetching descriptions (faster)")
    parser.add_argument("--output", type=str,
                        help="Output JSON file (default: library.json)")

    args = parser.parse_args()

    headless = not args.visible
    fetch_descriptions = not args.no_descriptions

    notebooks = sync_notebooks(
        headless=headless,
        timeout=args.timeout,
        fetch_descriptions=fetch_descriptions
    )

    if notebooks:
        output_path = Path(args.output) if args.output else LIBRARY_FILE
        save_to_library(notebooks, output_path)

        # Print summary
        print("\nSynced notebooks:")
        for i, nb in enumerate(notebooks, 1):
            desc = nb.get('description', '')[:50]
            if desc:
                print(f"  {i}. {nb['name']}")
                print(f"      {desc}...")
            else:
                print(f"  {i}. {nb['name']} (no description)")
    else:
        print("No notebooks found or error occurred")


if __name__ == "__main__":
    main()
