import urllib.request, json

code = (
    "import json\n"
    "# Ищем категории с именем Floors или Walls\n"
    "found = []\n"
    "for cat in doc.Settings.Categories:\n"
    "    try:\n"
    "        n = cat.Name\n"
    "        if n in ['Floors', 'Walls', 'Doors', 'Windows', 'Ceilings']:\n"
    "            elems = list(DB.FilteredElementCollector(doc).OfCategoryId(cat.Id).WhereElementIsNotElementType())\n"
    "            found.append({'name': n, 'count': len(elems)})\n"
    "    except Exception:\n"
    "        pass\n"
    "# Также проверяем sub-categories через SubCategories\n"
    "print(json.dumps({'found_english_names': found, 'total_categories': len(list(doc.Settings.Categories))}))\n"
)
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"execute_revit_code","arguments":{"code":code}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
with urllib.request.urlopen(req, timeout=30) as r:
    d = json.loads(r.read())
    print(d["result"]["content"][0]["text"])
