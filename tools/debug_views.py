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
        return d["result"]["content"][0]["text"]

# 1. Список видов через MCP (используем напрямую JSON чтобы видеть raw names)
views_text = mcp_call("list_revit_views")
views = json.loads(views_text)
all_names = []
for vtype, vlist in views.get("views_by_type", {}).items():
    for v in (vlist or [])[:2]:
        if isinstance(v, str):
            all_names.append((vtype, v, repr(v)))

print("First 6 view names:")
for vtype, name, rep in all_names[:6]:
    print("  [{}] {} repr={}".format(vtype, name[:40], rep[:60]))

# 2. Попробуем РАЗНЫЕ варианты имён из available_views в ошибке
test_name = "01 Этаж +0,000"
encoded = quote(test_name)
print("\nTrying view name:", repr(test_name))
print("URL-encoded:", encoded)

# Прямой GET к pyRevit
try:
    url = BASE_REVIT + "/get_view/" + encoded
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=15) as r:
        raw = r.read()
        print("SUCCESS! response size:", len(raw), "bytes")
except urllib.error.HTTPError as e:
    body = e.read().decode("utf-8", errors="replace")
    parsed = json.loads(body) if body.startswith("{") else body
    if isinstance(parsed, dict):
        avail = parsed.get("available_views", [])
        print("404 - available_views count:", len(avail))
        print("First 5 available:", [v[:40] for v in avail[:5]])
        print("First available repr:", [repr(v) for v in avail[:2]])
    else:
        print("404 body:", body[:300])
