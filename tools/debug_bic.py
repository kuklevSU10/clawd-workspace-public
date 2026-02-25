import urllib.request, json

code = (
    "import json\n"
    "# Тест: что возвращает getattr для разных категорий\n"
    "tests = ['OST_Walls', 'OST_Floors', 'OST_Doors', 'OST_Windows']\n"
    "result = {}\n"
    "for name in tests:\n"
    "    bic = getattr(DB.BuiltInCategory, name, None)\n"
    "    result['getattr_' + name] = str(bic) if bic is not None else 'None'\n"
    "    if bic is not None:\n"
    "        try:\n"
    "            cat = doc.Settings.Categories.get_Item(bic)\n"
    "            result['cat_' + name] = cat.Name if cat else 'None'\n"
    "            # Сколько элементов\n"
    "            elems = list(DB.FilteredElementCollector(doc).OfCategoryId(cat.Id).WhereElementIsNotElementType())\n"
    "            result['count_' + name] = len(elems)\n"
    "        except Exception as e:\n"
    "            result['cat_error_' + name] = str(e)[:50]\n"
    "print(json.dumps(result))\n"
)
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"execute_revit_code","arguments":{"code":code}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
with urllib.request.urlopen(req, timeout=60) as r:
    d = json.loads(r.read())
    text = d["result"]["content"][0]["text"]
    try:
        parsed = json.loads(text)
        for k, v in sorted(parsed.items()):
            print("{}: {}".format(k, v))
    except Exception:
        print(text[:500])
