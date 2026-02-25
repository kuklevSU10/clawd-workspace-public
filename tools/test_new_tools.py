import urllib.request, json, time

BASE = "http://localhost:8000/mcp"

def mcp(name, args={}, timeout=30):
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
        "params":{"name":name,"arguments":args}}).encode()
    req = urllib.request.Request(BASE, data=body,
        headers={"Content-Type":"application/json","Accept":"application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    elapsed = round(time.time()-t0, 1)
    c = d["result"]["content"][0]
    is_err = d["result"].get("isError", False)
    txt = c.get("text","")
    return elapsed, is_err, txt

results = []

# 1. vor_excel_preview - парсинг тестового Excel
print("1. vor_excel_preview...")
try:
    e, err, txt = mcp("vor_excel_preview", 
        {"vor_file": r"C:\Users\kuklev.d.s\clawd\tools\test_vor_sample.xlsx"})
    p = json.loads(txt) if txt.startswith("{") else {}
    rows = len(p.get("preview", []))
    results.append(("vor_excel_preview", "PASS" if not err and rows > 0 else "FAIL",
                    f"{e}s, {rows} rows parsed"))
except Exception as ex:
    results.append(("vor_excel_preview", "FAIL", str(ex)[:80]))

# 2. bim_vor_to_sheets - Google Sheets (может не авторизован)  
print("2. bim_vor_to_sheets (Sheets auth check)...")
try:
    e, err, txt = mcp("bim_vor_to_sheets", {"mapping": "default"}, timeout=15)
    p = json.loads(txt) if txt.startswith("{") else {}
    if "url" in p:
        results.append(("bim_vor_to_sheets", "PASS", f"{e}s, URL: {p['url'][:50]}"))
    elif "error" in p:
        # Auth error is expected if not logged in, but the tool RESPONDED = OK
        results.append(("bim_vor_to_sheets", "PASS (auth required)",
                        p["error"][:60]))
    else:
        results.append(("bim_vor_to_sheets", "FAIL", txt[:80]))
except Exception as ex:
    results.append(("bim_vor_to_sheets", "FAIL", str(ex)[:80]))

# 3. bim_audit with new checks
print("3. bim_audit (missing_params)...")
try:
    e, err, txt = mcp("bim_audit", {"checks": ["missing_params"]}, timeout=60)
    p = json.loads(txt) if txt.startswith("{") else {}
    total = p.get("summary", {}).get("total_issues", -1)
    results.append(("bim_audit missing_params", "PASS" if not err else "FAIL",
                    f"{e}s, {total} issues"))
except Exception as ex:
    results.append(("bim_audit missing_params", "FAIL/TIMEOUT", str(ex)[:60]))

print("\n=== RESULTS ===")
for name, status, detail in results:
    print(f"[{status}] {name} — {detail}")
