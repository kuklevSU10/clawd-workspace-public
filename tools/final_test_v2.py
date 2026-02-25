import urllib.request, json, time, base64

BASE = "http://localhost:8000/mcp"

def mcp(name, args={}, timeout=120):
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
        "params":{"name":name,"arguments":args}}).encode()
    req = urllib.request.Request(BASE, data=body,
        headers={"Content-Type":"application/json","Accept":"application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    elapsed = round(time.time()-t0, 1)
    c = d["result"]["content"][0]
    return elapsed, d["result"].get("isError",False), c.get("type"), c.get("text") or c.get("data","")

results = []

# 1. list_category_parameters
print("1. list_category_parameters (Стены)...")
try:
    e, err, tp, txt = mcp("list_category_parameters",
        {"category_name":"\u0421\u0442\u0435\u043d\u044b"}, timeout=30)
    p = json.loads(txt) if isinstance(txt,str) and txt.strip().startswith("{") else {}
    n = len(p.get("parameters",[]))
    ok = not err and n > 0
    results.append(("list_category_parameters", "PASS" if ok else "FAIL",
                    "{}s, {} params".format(e, n)))
except Exception as ex:
    results.append(("list_category_parameters", "FAIL", str(ex)[:80]))

# 2. color_splash Floors (Перекрытия) - shorter wait
print("2. color_splash Floors (takes ~60s, be patient)...")
try:
    e, err, tp, txt = mcp("color_splash",
        {"category_name":"\u041f\u0435\u0440\u0435\u043a\u0440\u044b\u0442\u0438\u044f",
         "parameter_name":"Level"}, timeout=120)
    ok = not err
    p = json.loads(txt) if isinstance(txt,str) and txt.strip().startswith("{") else {}
    colored = p.get("elements_colored", p.get("total_colored", "?"))
    results.append(("color_splash Floors", "PASS" if ok else "FAIL",
                    "{}s, {} elements".format(e, colored)))
except Exception as ex:
    results.append(("color_splash Floors", "FAIL/TIMEOUT", str(ex)[:60]))

# 3. get_revit_view {3D}
print("3. get_revit_view {3D}...")
try:
    e, err, tp, txt = mcp("get_revit_view", {"view_name":"{3D}"}, timeout=60)
    if tp == "image":
        sz = len(base64.b64decode(txt))
        results.append(("get_revit_view {3D}", "PASS", "{}s, {}KB".format(e, sz//1024)))
    else:
        results.append(("get_revit_view {3D}", "FAIL", str(txt)[:80]))
except Exception as ex:
    results.append(("get_revit_view {3D}", "FAIL", str(ex)[:60]))

# 4. get_revit_view Cyrillic
print("4. get_revit_view Cyrillic...")
try:
    e, err, tp, txt = mcp("get_revit_view",
        {"view_name":"01 \u042d\u0442\u0430\u0436 +0,000"}, timeout=60)
    if tp == "image":
        sz = len(base64.b64decode(txt))
        results.append(("get_revit_view Cyrillic", "PASS", "{}s, {}KB".format(e, sz//1024)))
    else:
        results.append(("get_revit_view Cyrillic", "FAIL", str(txt)[:80]))
except Exception as ex:
    results.append(("get_revit_view Cyrillic", "FAIL", str(ex)[:60]))

print("\n=== FINAL RESULTS ===")
passes = sum(1 for _,s,_ in results if s=="PASS")
for name, status, detail in results:
    print("[{}] {} — {}".format(status, name, detail))
print("\n{}/{} PASS".format(passes, len(results)))
