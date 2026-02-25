import urllib.request, json

def call(name, args={}):
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
        "params":{"name":name,"arguments":args}}).encode()
    req = urllib.request.Request("http://localhost:8000/mcp", data=body,
        headers={"Content-Type":"application/json","Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read())
        text = d["result"]["content"][0]["text"]
        is_err = d["result"].get("isError", False)
        try:
            return is_err, json.loads(text)
        except Exception:
            return is_err, text

print("=== Тест 3 PENDING_RELOAD инструментов после reload ===\n")

# 1. list_category_parameters
err, r = call("list_category_parameters", {"category_name": "Walls"})
if err:
    print("[FAIL] list_category_parameters: isError")
elif isinstance(r, dict) and r.get("status") == "error":
    print("[FAIL] list_category_parameters:", r.get("message","?"))
elif isinstance(r, str) and "error" in r.lower():
    print("[FAIL] list_category_parameters:", r[:150])
else:
    count = len(r.get("parameters",[])) if isinstance(r,dict) else "?"
    print("[PASS] list_category_parameters: {} параметров".format(count))

# 2. color_splash
err, r = call("color_splash", {"category_name": "Walls", "parameter_name": "Family"})
if err:
    print("[FAIL] color_splash: isError")
elif isinstance(r, str) and "not found" in r.lower():
    print("[FAIL] color_splash:", r[:150])
elif isinstance(r, dict) and r.get("status") == "error":
    print("[FAIL] color_splash:", r.get("message","?"))
else:
    print("[PASS] color_splash:", str(r)[:200])

# 3. clear_colors
err, r = call("clear_colors", {"category_name": "Walls"})
if err:
    print("[FAIL] clear_colors: isError")
elif isinstance(r, str) and "not found" in r.lower():
    print("[FAIL] clear_colors:", r[:150])
elif isinstance(r, dict) and r.get("status") == "error":
    print("[FAIL] clear_colors:", r.get("message","?"))
else:
    print("[PASS] clear_colors:", str(r)[:200])

# 4. get_revit_view (URL decode fix)
from urllib.parse import quote
err, views = call("list_revit_views", {})
view_name = None
if isinstance(views, dict):
    for vtype, vlist in views.get("views_by_type", {}).items():
        if vlist and isinstance(vlist, list):
            view_name = vlist[0] if isinstance(vlist[0], str) else None
            if view_name:
                break
if view_name:
    err, r = call("get_revit_view", {"view_name": view_name})
    if err or (isinstance(r, str) and "not found" in r.lower()):
        print("[FAIL] get_revit_view: view '{}' not found".format(view_name[:40]))
    else:
        keys = list(r.keys()) if isinstance(r,dict) else type(r).__name__
        print("[PASS] get_revit_view: keys={}".format(keys))
else:
    print("[SKIP] get_revit_view: no view names")

print("\nДонЕ.")
