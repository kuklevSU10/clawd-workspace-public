import urllib.request, json, time, base64

BASE = "http://localhost:8000/mcp"

def mcp(name, args={}, timeout=90):
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
        "params":{"name":name,"arguments":args}}).encode()
    req = urllib.request.Request(BASE, data=body,
        headers={"Content-Type":"application/json","Accept":"application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    elapsed = round(time.time()-t0, 2)
    c = d["result"]["content"][0]
    is_err = d["result"].get("isError", False)
    return elapsed, is_err, c.get("type"), c.get("text") or c.get("data","")

results = []

# 1. list_category_parameters (Walls)
print("Testing list_category_parameters...")
try:
    e, err, tp, txt = mcp("list_category_parameters", {"category_name":"Walls"})
    parsed = json.loads(txt) if isinstance(txt,str) and txt.startswith("{") else {}
    n = len(parsed.get("parameters",[]))
    ok = not err and n > 0
    results.append(("list_category_parameters Walls", "PASS" if ok else "FAIL", "{}s, {} params".format(e, n)))
except Exception as ex:
    results.append(("list_category_parameters", "FAIL", str(ex)[:80]))

# 2. color_splash Doors (smaller category, ~3229 elements)
print("Testing color_splash Doors (may take ~60s)...")
try:
    e, err, tp, txt = mcp("color_splash",
        {"category_name":"Doors","parameter_name":"Mark"}, timeout=120)
    ok = not err
    results.append(("color_splash Doors", "PASS" if ok else "FAIL", "{}s".format(e)))
except Exception as ex:
    results.append(("color_splash Doors", "FAIL/TIMEOUT", str(ex)[:60]))

# 3. get_revit_view {3D}
print("Testing get_revit_view {3D}...")
try:
    e, err, tp, txt = mcp("get_revit_view", {"view_name":"{3D}"}, timeout=60)
    if tp == "image":
        sz = len(base64.b64decode(txt)) if txt else 0
        results.append(("get_revit_view {3D}", "PASS", "{}s, {}KB".format(e, sz//1024)))
    else:
        results.append(("get_revit_view {3D}", "FAIL", str(txt)[:80]))
except Exception as ex:
    results.append(("get_revit_view {3D}", "FAIL", str(ex)[:60]))

# 4. get_revit_view Cyrillic
print("Testing get_revit_view Cyrillic...")
try:
    e, err, tp, txt = mcp("get_revit_view",
        {"view_name":"01 \u042d\u0442\u0430\u0436 +0,000"}, timeout=60)
    if tp == "image":
        sz = len(base64.b64decode(txt)) if txt else 0
        results.append(("get_revit_view Cyrillic", "PASS", "{}s, {}KB".format(e, sz//1024)))
    else:
        results.append(("get_revit_view Cyrillic", "FAIL", str(txt)[:80]))
except Exception as ex:
    results.append(("get_revit_view Cyrillic", "FAIL", str(ex)[:60]))

print("\n=== FINAL RESULTS ===")
for name, status, detail in results:
    print("[{}] {} — {}".format(status, name, detail))

