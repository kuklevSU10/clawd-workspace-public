import urllib.request, json
from urllib.parse import quote

BASE_REVIT = "http://localhost:48884/revit_mcp"
BASE_MCP = "http://localhost:8000"

def revit_get_direct(endpoint, timeout=30):
    req = urllib.request.Request(BASE_REVIT + endpoint)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def mcp_call(name, args={}, timeout=30):
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
        "params":{"name":name,"arguments":args}}).encode()
    req = urllib.request.Request(BASE_MCP+"/mcp", data=body,
        headers={"Content-Type":"application/json","Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
        text = d["result"]["content"][0]["text"]
        try:
            return json.loads(text)
        except Exception:
            return text

# 1. Получаем список видов
views = mcp_call("list_revit_views")
view_name = None
for vtype, vlist in views.get("views_by_type", {}).items():
    if vlist and isinstance(vlist, list) and isinstance(vlist[0], str):
        view_name = vlist[0]
        print("Using view '{}' (type: {})".format(view_name[:50], vtype))
        break

# 2. Тестируем прямой вызов pyRevit Routes с URL-encoded именем
if view_name:
    encoded = quote(view_name)
    print("\nDirect pyRevit Routes test:")
    print("URL: /get_view/{}".format(encoded[:60]))
    try:
        r = revit_get_direct("/get_view/" + encoded, timeout=30)
        print("Direct result type:", type(r).__name__, "keys:", list(r.keys())[:4] if isinstance(r,dict) else r[:100])
    except Exception as e:
        print("Direct error:", e)

    # 3. Тестируем через MCP
    print("\nMCP get_revit_view test:")
    try:
        r = mcp_call("get_revit_view", {"view_name": view_name}, timeout=30)
        print("MCP result type:", type(r).__name__, "keys:" if isinstance(r,dict) else "=", list(r.keys())[:4] if isinstance(r,dict) else str(r)[:100])
    except Exception as e:
        print("MCP error:", e)
