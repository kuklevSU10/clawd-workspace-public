import urllib.request, json

# 1. Через execute_revit_code - сколько View объектов?
code = (
    "import json\n"
    "all_views = list(DB.FilteredElementCollector(doc).OfClass(DB.View).ToElements())\n"
    "by_type = {}\n"
    "for v in all_views:\n"
    "    try:\n"
    "        vt = str(v.ViewType)\n"
    "        n = v.Name\n"
    "        n_str = n.strip() if isinstance(n, unicode) else n.decode('utf-8','r').strip()\n"
    "        if vt not in by_type: by_type[vt] = []\n"
    "        by_type[vt].append(n_str[:30])\n"
    "    except Exception as e: pass\n"
    # Ищем конкретно floor plans и ceiling plans
    "floor_ceilings = [(k, len(v)) for k,v in by_type.items() if 'Plan' in k]\n"
    "print(json.dumps({'total': len(all_views), 'by_type_count': {k: len(v) for k,v in by_type.items()}, 'plan_samples': {k: v[:3] for k,v in by_type.items() if 'Plan' in k}}))\n"
)
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"execute_revit_code","arguments":{"code":code}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
with urllib.request.urlopen(req, timeout=30) as r:
    d = json.loads(r.read())
    parsed = json.loads(d["result"]["content"][0]["text"])
    print("Total views via execute_revit_code:", parsed["total"])
    print("By type:", parsed.get("by_type_count"))
    print("Plan samples:", parsed.get("plan_samples"))
