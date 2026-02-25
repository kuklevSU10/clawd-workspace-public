"""
Fetch Building Coder Blog posts via GitHub Contents API.
Скачиваем только HTML файлы из /a/ — без клонирования 2GB репо.
"""
import urllib.request, json, os, time, base64, re, sys

REPO = "jeremytammik/tbc"
BRANCH = "gh-pages"
API_BASE = "https://api.github.com"
TBC_DIR = r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp\data\tbc_blog"

def gh_get(path):
    url = f"{API_BASE}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "tbc-fetcher"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

# Шаг 1: получить список файлов в /a/
print("Step 1: Listing /a/ directory via GitHub API...", flush=True)
try:
    items = gh_get(f"/repos/{REPO}/contents/a?ref={BRANCH}")
    html_files = []
    print(f"Found {len(items)} total items", flush=True)
except Exception as e:
    html_files = []
    print(f"Listing error: {e}", flush=True)

# Всегда используем Trees API — он полный (2109 файлов)
print("Using Trees API for full file list...", flush=True)
tree = gh_get(f"/repos/{REPO}/git/trees/{BRANCH}?recursive=1")
all_items = tree.get("tree", [])
html_files = [x for x in all_items
              if x["path"].startswith("a/") and not "/" in x["path"][2:]
              and (x["path"].endswith(".htm") or x["path"].endswith(".html"))
              and x.get("type") == "blob"]
print(f"Found {len(html_files)} blog posts via Trees API", flush=True)

# Ограничиться последними N файлами (по алфавиту = хронологически)
MAX_FILES = 300
html_files_sorted = sorted(html_files, key=lambda x: x.get("path", x.get("name", "")))
html_files_to_fetch = html_files_sorted[-MAX_FILES:]  # последние 300
print(f"Will download last {len(html_files_to_fetch)} files", flush=True)

# Шаг 2: скачать содержимое
os.makedirs(os.path.join(TBC_DIR, "a"), exist_ok=True)
downloaded = 0
skipped = 0

for i, f in enumerate(html_files_to_fetch):
    path = f.get("path", f.get("name", ""))
    fname = os.path.basename(path)
    out_path = os.path.join(TBC_DIR, "a", fname)

    if os.path.exists(out_path):
        skipped += 1
        continue

    try:
        url = f["download_url"] if "download_url" in f else \
              f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{path}"
        req = urllib.request.Request(url, headers={"User-Agent": "tbc-fetcher"})
        with urllib.request.urlopen(req, timeout=30) as r:
            content = r.read()
        with open(out_path, "wb") as fh:
            fh.write(content)
        downloaded += 1
        if downloaded % 20 == 0:
            print(f"  Progress: {downloaded}/{len(html_files_to_fetch)}...", flush=True)
        time.sleep(0.05)  # rate limit
    except Exception as e:
        print(f"  SKIP {fname}: {e}", flush=True)

print(f"\nDone: {downloaded} downloaded, {skipped} already existed", flush=True)
print(f"Total in dir: {len(os.listdir(os.path.join(TBC_DIR, 'a')))}", flush=True)
