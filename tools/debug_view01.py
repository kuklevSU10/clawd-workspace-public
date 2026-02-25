import urllib.request, json

code = (
    "import json\n"
    "all_views = list(DB.FilteredElementCollector(doc).OfClass(DB.View).ToElements())\n"
    "results = []\n"
    "for v in all_views:\n"
    "    try:\n"
    "        n = v.Name\n"
    "        n_u = n if isinstance(n, unicode) else n.decode('utf-8','r')\n"
    "        # Check if starts with 01\n"
    "        if n_u.strip().startswith('0') or 'Plan' in str(v.ViewType):\n"
    "            results.append({'name': n_u[:40], 'type': str(v.ViewType), 'id': v.Id.IntegerValue})\n"
    "    except Exception as e: pass\n"
    "print(json.dumps({'count': len(results), 'views': results[:15]}))\n"
)
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"execute_revit_code","arguments":{"code":code}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
with urllib.request.urlopen(req, timeout=30) as r:
    d = json.loads(r.read())
    parsed = json.loads(d["result"]["content"][0]["text"])
    print("Views starting with 0 or Plan type:", parsed["count"])
    for v in parsed["views"][:10]:
        print("  [{}] id={} name={}".format(v["type"][:15], v["id"], v["name"][:40]))
