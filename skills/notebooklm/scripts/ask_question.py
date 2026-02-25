#!/usr/bin/env python3
"""
Simple NotebookLM Question Interface
Based on MCP server implementation - simplified without sessions

Implements hybrid auth approach:
- Persistent browser profile (user_data_dir) for fingerprint consistency
- Manual cookie injection from state.json for session cookies (Playwright bug workaround)
See: https://github.com/microsoft/playwright/issues/36139
"""

import argparse
import sys
import time
import re
from pathlib import Path

from patchright.sync_api import sync_playwright

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from auth_manager import AuthManager
from notebook_manager import NotebookLibrary
from config import (
    QUERY_INPUT_SELECTORS,
    RESPONSE_SELECTORS,
    LOADING_SELECTORS,
    QUERY_TIMEOUT_SECONDS,
    STABILIZATION_SECONDS,
    POLL_INTERVAL_SECONDS,
    MIN_STABLE_CHECKS,
    RETRY_COUNT,
    RETRY_DELAY_SECONDS,
    TELEGRAM_MAX_LENGTH,
)
from browser_utils import BrowserFactory, StealthUtils


# Follow-up reminder (adapted from MCP server for stateless operation)
# Since we don't have persistent sessions, we encourage comprehensive questions
FOLLOW_UP_REMINDER = (
    "\n\nEXTREMELY IMPORTANT: Is that ALL you need to know? "
    "You can always ask another question! Think about it carefully: "
    "before you reply to the user, review their original request and this answer. "
    "If anything is still unclear or missing, ask me another comprehensive question "
    "that includes all necessary context (since each question opens a new browser session)."
)


def wait_for_stable_answer(page, timeout_seconds: float = None) -> str:
    """
    Wait for NotebookLM answer to appear and stabilize in DOM.
    
    This function:
    1. Waits for response element to appear
    2. Waits for loading indicators to disappear
    3. Waits for text to stop changing (stabilization)
    4. Returns the final stable text
    
    Args:
        page: patchright Page object
        timeout_seconds: Maximum wait time (default from config)
    
    Returns:
        str: The answer text, or empty string if timeout
    """
    timeout = timeout_seconds or QUERY_TIMEOUT_SECONDS
    stabilization = STABILIZATION_SECONDS
    poll_interval = POLL_INTERVAL_SECONDS
    min_checks = MIN_STABLE_CHECKS
    
    start_time = time.time()
    last_text = ""
    stable_count = 0
    stable_since = None
    
    print(f"  [*] Waiting for answer (timeout={timeout}s, stabilization={stabilization}s)...", flush=True)
    
    while True:
        elapsed = time.time() - start_time
        
        # Check timeout
        if elapsed > timeout:
            if last_text.strip():
                print(f"  [WARN] Timeout reached, but have text ({len(last_text)} chars)", flush=True)
                return last_text.strip()
            print(f"  [*] Timeout: no answer after {timeout}s", flush=True)
            return ""
        
        # Check for loading indicators
        is_loading = False
        for loading_selector in LOADING_SELECTORS:
            try:
                loading_el = page.query_selector(loading_selector)
                if loading_el and loading_el.is_visible():
                    is_loading = True
                    break
            except:
                pass
        
        if is_loading:
            # Reset stability while loading
            stable_count = 0
            stable_since = None
            time.sleep(poll_interval)
            continue
        
        # Try to get answer text from DOM
        current_text = ""
        for selector in RESPONSE_SELECTORS:
            try:
                elements = page.query_selector_all(selector)
                if elements:
                    # Get the last (newest) response
                    latest = elements[-1]
                    text = latest.inner_text()
                    if text and text.strip():
                        current_text = text.strip()
                        break
            except Exception as e:
                continue
        
        # Check text stability
        if current_text:
            if current_text == last_text:
                stable_count += 1
                
                if stable_since is None:
                    stable_since = time.time()
                    print(f"  [*] Text stabilizing ({len(current_text)} chars)...")
                
                stable_duration = time.time() - stable_since
                
                # Need both: enough stable checks AND enough stable time
                if stable_count >= min_checks and stable_duration >= stabilization:
                    print(f"  [*] Text stable for {stable_duration:.1f}s ({stable_count} checks)")
                    return current_text
            else:
                # Text changed - reset stability
                stable_count = 0
                stable_since = None
                if current_text and current_text != last_text:
                    print(f"  [*] Text updated ({len(current_text)} chars)...")
                last_text = current_text
        
        time.sleep(poll_interval)
    
    return ""


def copy_answer_human_like(page) -> str:
    """
    Select all text in the last response and copy it to clipboard (Ctrl+C).
    This captures the text exactly as a user would.
    """
    print("  [*] Copying answer via Ctrl+C...")
    
    # 1. Find the last response element
    element_handle = None
    for selector in RESPONSE_SELECTORS:
        try:
            elements = page.query_selector_all(selector)
            if elements:
                element_handle = elements[-1]
                break
        except:
            continue
            
    if not element_handle:
        print("  [*] Could not find element to copy")
        return ""

    try:
        # 2. Select text using JS (reliable range selection)
        page.evaluate("""(element) => {
            const range = document.createRange();
            range.selectNodeContents(element);
            const selection = window.getSelection();
            selection.removeAllRanges();
            selection.addRange(range);
            element.focus();
        }""", element_handle)
        
        # 3. Simulate Ctrl+C
        page.keyboard.press("Control+C")
        
        # 4. Read clipboard
        # Small delay for clipboard IO
        time.sleep(0.3) 
        clipboard_text = page.evaluate("navigator.clipboard.readText()")
        
        print(f"  [*] Copied {len(clipboard_text)} chars from clipboard")
        return clipboard_text
        
    except Exception as e:
        print(f"  [WARN] Ctrl+C copy failed: {e}", flush=True)
        # Fallback to inner_text if copy fails
        try:
            return element_handle.inner_text()
        except:
            return ""


def split_for_telegram(text: str, max_length: int = None) -> list:
    """
    Split text for Telegram message limit.
    
    Splits by paragraphs first, then sentences, then hard cut.
    Adds part numbers if split into multiple messages.
    
    Args:
        text: Original text
        max_length: Max length per message (default from config)
    
    Returns:
        list: List of message parts
    """
    limit = max_length or TELEGRAM_MAX_LENGTH
    
    if len(text) <= limit:
        return [text]
    
    parts = []
    current_part = ""
    
    # Try splitting by paragraphs
    paragraphs = text.split("\n\n")
    
    for para in paragraphs:
        if len(para) > limit:
            # Save current part first
            if current_part:
                parts.append(current_part.strip())
                current_part = ""
            
            # Split long paragraph by sentences
            sentences = para.replace(". ", ".\n").split("\n")
            for sentence in sentences:
                if len(sentence) > limit:
                    # Hard split
                    for i in range(0, len(sentence), limit - 50):
                        chunk = sentence[i:i + limit - 50]
                        parts.append(chunk.strip())
                elif len(current_part) + len(sentence) + 1 <= limit:
                    current_part += sentence + " "
                else:
                    parts.append(current_part.strip())
                    current_part = sentence + " "
        
        elif len(current_part) + len(para) + 2 <= limit:
            current_part += para + "\n\n"
        else:
            parts.append(current_part.strip())
            current_part = para + "\n\n"
    
    if current_part.strip():
        parts.append(current_part.strip())
    
    # Add part numbers if multiple parts
    if len(parts) > 1:
        parts = [f"[{i+1}/{len(parts)}]\n\n{part}" for i, part in enumerate(parts)]
    
    return parts


def ask_notebooklm(question: str, notebook_url: str, headless: bool = True) -> str:
    """
    Ask a question to NotebookLM

    Args:
        question: Question to ask
        notebook_url: NotebookLM notebook URL
        headless: Run browser in headless mode

    Returns:
        Answer text from NotebookLM
    """
    print("[DEBUG] ask_notebooklm started", flush=True)
    auth = AuthManager()

    if not auth.is_authenticated():
        print("[WARN] Not authenticated. Run: python auth_manager.py setup", flush=True)
        return None

    print(f"[*] Asking: {question}", flush=True)
    print(f"[*] Notebook: {notebook_url}", flush=True)

    playwright = None
    context = None

    try:
        # Start playwright
        print("[DEBUG] Starting playwright...", flush=True)
        playwright = sync_playwright().start()
        print("[DEBUG] Playwright started", flush=True)

        # Подключаемся к clawd-браузеру через CDP (не запускаем новый)
        print("[DEBUG] Connecting to clawd browser via CDP...", flush=True)
        try:
            from config import CLAWD_BROWSER_CDP
            browser = playwright.chromium.connect_over_cdp(CLAWD_BROWSER_CDP)
            context = browser.contexts[0] if browser.contexts else browser.new_context()
            print(f"[DEBUG] Connected via CDP: {CLAWD_BROWSER_CDP}", flush=True)
        except Exception as e:
            print(f"[DEBUG] CDP failed ({e}), launching own browser...", flush=True)
            context = BrowserFactory.launch_persistent_context(playwright, headless=headless)
        print("[DEBUG] Browser context ready", flush=True)

        # Navigate to notebook
        # Use existing page if available to prevent multiple tabs/focus issues
        if context.pages:
            page = context.pages[0]
            print(f"  Reusing existing page: {page.url}", flush=True)
        else:
            page = context.new_page()

        print(f"  [*] Opening notebook: {notebook_url}", flush=True)
        try:
            page.goto(notebook_url, wait_until="domcontentloaded", timeout=120_000)
            print("[DEBUG] Navigation complete", flush=True)
        except Exception as e:
            print(f"  [WARN] Navigation warning (continuing): {e}", flush=True)

        # Wait for NotebookLM to load
        print("[DEBUG] Waiting 5s for page load...", flush=True)
        time.sleep(5)
        print(f"  Debug: Current URL: {page.url}", flush=True)
        
        # Check if login is required
        if "accounts.google.com" in page.url or "Sign in" in page.title():
            print("  [*] Redirected to login page. Please re-authenticate.", flush=True)
            return None

        # Wait for query input (MCP approach)
        print("  [*] Waiting for query input...", flush=True)
        query_element = None

        for i, selector in enumerate(QUERY_INPUT_SELECTORS):
            try:
                print(f"  [DEBUG] Trying selector {i+1}/{len(QUERY_INPUT_SELECTORS)}: {selector[:40]}...", flush=True)
                query_element = page.wait_for_selector(
                    selector,
                    timeout=30_000,
                    state="visible"  # Only check visibility, not disabled!
                )
                if query_element:
                    print(f"  [*] Found input: {selector}", flush=True)
                    break
            except Exception as e:
                print(f"  [DEBUG] Selector failed: {str(e)[:50]}", flush=True)
                continue

        if not query_element:
            print("  [*] Could not find query input", flush=True)
            return None

        # Type question (human-like, fast)
        print("  [*] Typing question...", flush=True)
        
        # Use primary selector for typing
        input_selector = QUERY_INPUT_SELECTORS[0]
        StealthUtils.human_type(page, input_selector, question)

        # Submit
        print("  [*] Submitting...", flush=True)
        page.keyboard.press("Enter")

        # Small pause before waiting for answer
        StealthUtils.random_delay(500, 1500)

        # Wait for stable answer using improved DOM extraction
        answer = wait_for_stable_answer(page)

        if not answer:
            print("  [*] No answer received")
            return None

        # STABILITY REACHED - NOW COPY
        print("  [*] Answer stable. Performing human copy...", flush=True)
        final_answer = copy_answer_human_like(page)
        
        if not final_answer:
            # Fallback to the stable text we already have if copy completely fails
            print("  [WARN] Fallback to captured DOM text", flush=True)
            final_answer = answer

        print(f"  [*] Got answer ({len(final_answer)} chars)!")
        # Add follow-up reminder to encourage comprehensive answers
        return final_answer + FOLLOW_UP_REMINDER

    except Exception as e:
        print(f"  [*] Error: {e}")
        import traceback
        traceback.print_exc()
        return None

    finally:
        # НЕ закрываем clawd-браузер — он должен оставаться открытым
        # Просто останавливаем playwright (отключаемся от CDP)
        if playwright:
            try:
                playwright.stop()
            except:
                pass


def main():
    print("DEBUG: Script started", flush=True)
    parser = argparse.ArgumentParser(description='Ask NotebookLM a question')

    parser.add_argument('--question', help='Question to ask')
    parser.add_argument('--stdin', action='store_true', help='Read question from stdin (UTF-8)')
    parser.add_argument('--question-file', help='Read question from UTF-8 file')
    parser.add_argument('--notebook-url', help='NotebookLM notebook URL')
    parser.add_argument('--notebook-id', help='Notebook ID from library')
    parser.add_argument('--show-browser', action='store_true', help='Show browser')

    args = parser.parse_args()
    
    # Get question from file, stdin, or argument
    if args.question_file:
        with open(args.question_file, 'r', encoding='utf-8') as f:
            question = f.read().strip()
        print(f"[*] Question from file: {len(question)} chars", flush=True)
    elif args.stdin:
        import sys
        question = sys.stdin.read().strip()
        print(f"[*] Question from stdin: {len(question)} chars", flush=True)
    elif args.question:
        question = args.question
    else:
        print("[*] Error: provide --question, --stdin, or --question-file", flush=True)
        return 1
    
    args.question = question

    # Resolve notebook URL
    notebook_url = args.notebook_url

    if not notebook_url and args.notebook_id:
        library = NotebookLibrary()
        notebook = library.get_notebook(args.notebook_id)
        if notebook:
            notebook_url = notebook['url']
        else:
            print(f"[*] Notebook '{args.notebook_id}' not found")
            return 1

    if not notebook_url:
        # Check for active notebook first
        library = NotebookLibrary()
        active = library.get_active_notebook()
        if active:
            notebook_url = active['url']
            print(f"[*] Using active notebook: {active['name']}")
        else:
            # Show available notebooks
            notebooks = library.list_notebooks()
            if notebooks:
                print("\n[*] Available notebooks:")
                for nb in notebooks:
                    mark = " [ACTIVE]" if nb.get('id') == library.active_notebook_id else ""
                    print(f"  {nb['id']}: {nb['name']}{mark}")
                print("\nSpecify with --notebook-id or set active:")
                print("python scripts/run.py notebook_manager.py activate --id ID")
            else:
                print("[*] No notebooks in library. Add one first:")
                print("python scripts/run.py notebook_manager.py add --url URL --name NAME --description DESC --topics TOPICS")
            return 1

    # Ask the question
    answer = ask_notebooklm(
        question=args.question,
        notebook_url=notebook_url,
        headless=not args.show_browser
    )

    if answer:
        print("\n" + "=" * 60)
        print(f"Question: {args.question}")
        print("=" * 60)
        print()
        print(answer)
        print()
        print("=" * 60)
        return 0
    else:
        print("\n[*] Failed to get answer")
        return 1


if __name__ == "__main__":
    sys.exit(main())
