import urllib.request, json

code = (
    "import json\n"
    "walls = list(DB.FilteredElementCollector(doc)"
    ".OfCategory(DB.BuiltInCategory.OST_Walls)"
    ".WhereElementIsNotElementType())\n"
    "print(json.dumps({'wall_id': walls[0].Id.IntegerValue if walls else None}))\n"
)
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"execute_revit_code","arguments":{"code":code}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
with urllib.request.urlopen(req, timeout=30) as r:
    d = json.loads(r.read())
    text = d["result"]["content"][0]["text"]
    parsed = json.loads(text)
    print("wall_id:", parsed.get("wall_id"))
