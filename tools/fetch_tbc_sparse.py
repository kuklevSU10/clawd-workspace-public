"""
Fetch Building Coder Blog posts via sparse checkout (только /a/ папка).
Это сильно меньше чем весь repo (~500 HTML файлов вместо 312MB).
"""
import subprocess, sys, os

TBC_DIR = r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\revit-docs-mcp\data\tbc_blog"
REMOTE = "https://github.com/jeremytammik/tbc.git"

os.makedirs(TBC_DIR, exist_ok=True)
os.chdir(TBC_DIR)

def run(args, **kw):
    print("$", " ".join(args), flush=True)
    r = subprocess.run(args, capture_output=True, text=True, **kw)
    if r.stdout.strip():
        print(r.stdout.strip(), flush=True)
    if r.stderr.strip():
        print(r.stderr.strip(), flush=True)
    return r.returncode

# Sparse checkout: только папка /a/ (HTML posts)
run(["git", "init"])
run(["git", "remote", "add", "origin", REMOTE])
run(["git", "config", "core.sparseCheckout", "true"])

# Записать sparse-checkout patterns
sc_path = os.path.join(TBC_DIR, ".git", "info", "sparse-checkout")
os.makedirs(os.path.dirname(sc_path), exist_ok=True)
with open(sc_path, "w") as f:
    f.write("/a/\n")  # только папка с HTML постами
print("Sparse checkout pattern: /a/", flush=True)

# Fetch с depth=1
print("Fetching (depth=1, only /a/)...", flush=True)
rc = run(["git", "fetch", "--depth=1", "origin", "master"], timeout=300)
if rc != 0:
    print("FETCH FAILED", flush=True)
    sys.exit(1)

# Checkout
rc = run(["git", "checkout", "master"])
if rc != 0:
    print("CHECKOUT FAILED", flush=True)
    sys.exit(1)

# Подсчёт
import glob
html_files = glob.glob(os.path.join(TBC_DIR, "a", "**", "*.html"), recursive=True)
print(f"\nDONE: {len(html_files)} HTML files in /a/", flush=True)
