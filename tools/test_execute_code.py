import urllib.request, json

code = "import json\nprint(json.dumps({'test': 'ok', 'walls': DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Walls).GetElementCount()}))\n"
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"execute_revit_code","arguments":{"code":code}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read())
        t = d["result"]["content"][0]["text"]
        print("Result:", t[:200])
        is_err = d["result"].get("isError", False)
        print("IsError:", is_err)
except Exception as e:
    print("Error:", e)
