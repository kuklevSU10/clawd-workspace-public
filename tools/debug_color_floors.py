import urllib.request, json

# Симулируем точно то что делает color_elements_by_parameter для Floors
code = (
    "import json\n"
    "category_name = 'Floors'\n"
    "categories = doc.Settings.Categories\n"
    "target_category = None\n"
    # Step 1: name loop
    "for cat in categories:\n"
    "    try:\n"
    "        if cat.Name == category_name:\n"
    "            target_category = cat\n"
    "            break\n"
    "    except: pass\n"
    # Step 2: BIC fallback
    "bic_name = None\n"
    "bic_count = None\n"
    "if not target_category:\n"
    "    try:\n"
    "        bic = getattr(DB.BuiltInCategory, 'OST_' + category_name, None)\n"
    "        bic_name = str(bic)\n"
    "        if bic is not None:\n"
    "            target_category = categories.get_Item(bic)\n"
    "    except Exception as e:\n"
    "        bic_name = 'ERR:' + str(e)[:30]\n"
    # Result
    "if target_category:\n"
    "    elems = list(DB.FilteredElementCollector(doc).OfCategoryId(target_category.Id).WhereElementIsNotElementType())\n"
    "    result = {'found_by': 'name' if not bic_name else 'bic', 'bic': bic_name, "
    "'cat_name': target_category.Name, 'elem_count': len(elems), 'cat_id': target_category.Id.IntegerValue}\n"
    "else:\n"
    "    result = {'found': False, 'bic': bic_name}\n"
    "print(json.dumps(result))\n"
)
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"execute_revit_code","arguments":{"code":code}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
with urllib.request.urlopen(req, timeout=30) as r:
    d = json.loads(r.read())
    print(d["result"]["content"][0]["text"])
