import urllib.request, json

# Проверяем что get_element_name возвращает для первых 10 ViewPlan элементов
code = (
    "import json\n"
    "all_views = list(DB.FilteredElementCollector(doc).OfClass(DB.View).ToElements())\n"
    "result = []\n"
    "for v in all_views:\n"
    "    if len(result) >= 10: break\n"
    "    try:\n"
    "        vtype = str(v.ViewType)\n"
    "        # Пробуем оба способа\n"
    "        try: name1 = v.Name\n"
    "        except: name1 = 'EX_NAME'\n"
    "        # Параметр DATUM_TEXT или VIEW_NAME\n"
    "        try:\n"
    "            p = v.get_Parameter(DB.BuiltInParameter.VIEW_NAME)\n"
    "            name2 = p.AsString() if p else 'NO_PARAM'\n"
    "        except: name2 = 'EX_PARAM'\n"
    "        if 'Plan' in vtype or 'ThreeD' in vtype:\n"
    "            result.append({'type': vtype, 'Name': name1, 'VIEW_NAME_param': name2})\n"
    "    except: pass\n"
    "print(json.dumps(result))\n"
)
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"execute_revit_code","arguments":{"code":code}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
with urllib.request.urlopen(req, timeout=30) as r:
    d = json.loads(r.read())
    parsed = json.loads(d["result"]["content"][0]["text"])
    for item in parsed[:5]:
        print(item)
