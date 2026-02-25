import urllib.request, json
from urllib.parse import quote

BASE_REVIT = "http://localhost:48884/revit_mcp"

def revit_get_view(view_name, timeout=30):
    encoded = quote(view_name)
    req = urllib.request.Request(BASE_REVIT + "/get_view/" + encoded)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            try:
                return {"type": "json", "data": json.loads(raw.decode("utf-8"))}
            except Exception:
                return {"type": "binary", "size": len(raw)}
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        return {"type": "error", "status": e.code, "body": body[:400]}

# Пробуем имена из available_views (3D виды которые может экспортировать)
test_names = [
    "\u0418\u043d\u0436\u0435\u043d\u0435\u0440\u0438\u044f",  # "Инженерия"  
    "\u042d\u0442\u0430\u0436\u0438",  # "Этажи"
    "{3D}",
]

for name in test_names:
    print("Testing view: '{}'".format(name), flush=True)
    r = revit_get_view(name, timeout=30)
    print("Result:", str(r)[:300])
    print()
