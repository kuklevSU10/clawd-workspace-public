import urllib.request, json
from urllib.parse import quote

BASE_REVIT = "http://localhost:48884/revit_mcp"
BASE_MCP = "http://localhost:8000"

def mcp_call(name, args={}, timeout=30):
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
        "params":{"name":name,"arguments":args}}).encode()
    req = urllib.request.Request(BASE_MCP+"/mcp", data=body,
        headers={"Content-Type":"application/json","Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
        text = d["result"]["content"][0]["text"]
        is_err = d["result"].get("isError", False)
        try:
            return is_err, json.loads(text)
        except Exception:
            return is_err, text

# 1. Находим реальное имя вида через execute_revit_code
code = (
    "import json\n"
    "v = doc.GetElement(DB.ElementId(365107))\n"
    "if v:\n"
    "    n = v.Name\n"
    "    n_u = n if isinstance(n, unicode) else n.decode('utf-8','r')\n"
    "    print(json.dumps({'view_name': n_u, 'type': str(v.ViewType), 'len': len(n_u)}))\n"
    "else:\n"
    "    print(json.dumps({'error': 'no view'}))\n"
)
err, r = mcp_call("execute_revit_code", {"code": code})
print("View by id 365107:", r)
view_name = r.get("view_name") if isinstance(r, dict) else None

# 2. Пробуем get_revit_view с этим именем
if view_name:
    print("\nAttempting get_revit_view with name:", repr(view_name))
    encoded = quote(view_name)
    print("Encoded URL:", encoded[:80])
    
    # Прямой запрос
    req = urllib.request.Request(BASE_REVIT + "/get_view/" + encoded)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            print("SUCCESS! Image size:", len(raw), "bytes")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        parsed = json.loads(body) if body.startswith("{") else body
        if isinstance(parsed, dict):
            print("404 error:", parsed.get("error"))
            available = parsed.get("available_views", [])
            print("First 3 available:", available[:3])
        else:
            print("Error:", body[:200])
