from patchright.sync_api import sync_playwright
import time

URL = "https://docs.google.com/spreadsheets/d/12KPn73IuE0SE6S_jHvH6InTDbILfkn0EhjVpLrUHg-U/edit#gid=902986173"
OUT = r"C:\Users\kuklev.d.s\clawd\tools\rascenka_screenshot.png"

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://localhost:18800")
    context = browser.contexts[0]
    
    # Find existing tab or create new one
    page = None
    for pg in context.pages:
        if "docs.google.com" in pg.url:
            page = pg
            break
    
    if page is None:
        page = context.new_page()
    
    page.goto(URL, wait_until="networkidle", timeout=30000)
    time.sleep(3)
    
    page.screenshot(path=OUT, full_page=False)
    print(f"Screenshot saved to {OUT}", flush=True)
    print(f"URL: {page.url}", flush=True)
