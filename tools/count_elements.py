import urllib.request, json

code = (
    "import json\n"
    "cats = ['OST_Walls','OST_Doors','OST_Windows','OST_Floors','OST_Ceilings']\n"
    "result = {}\n"
    "for cat_name in cats:\n"
    "    bic = getattr(DB.BuiltInCategory, cat_name, None)\n"
    "    if bic:\n"
    "        elems = list(DB.FilteredElementCollector(doc).OfCategory(bic).WhereElementIsNotElementType())\n"
    "        result[cat_name] = len(elems)\n"
    "print(json.dumps(result))\n"
)
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"execute_revit_code","arguments":{"code":code}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
with urllib.request.urlopen(req, timeout=30) as r:
    d = json.loads(r.read())
    print(d["result"]["content"][0]["text"])
