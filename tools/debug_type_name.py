import urllib.request, json

# Ищем как достать имя типа в IronPython
code = (
    "import json\n"
    "walls = list(DB.FilteredElementCollector(doc)"
    ".OfCategory(DB.BuiltInCategory.OST_Walls)"
    ".WhereElementIsNotElementType().ToElements())\n"
    "w = walls[0] if walls else None\n"
    "if w:\n"
    "    tid = w.GetTypeId()\n"
    "    te = doc.GetElement(tid)\n"
    "    methods = {}\n"
    "    # Способ 1: FamilyName\n"
    "    try: methods['FamilyName'] = te.FamilyName\n"
    "    except Exception as e: methods['FamilyName'] = 'ERR:'+str(e)[:30]\n"
    "    # Способ 2: parameter SYMBOL_NAME_PARAM\n"
    "    try:\n"
    "        p = te.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)\n"
    "        methods['SYMBOL_NAME'] = p.AsString() if p else None\n"
    "    except Exception as e: methods['SYMBOL_NAME'] = 'ERR:'+str(e)[:30]\n"
    "    # Способ 3: ALL_MODEL_TYPE_NAME\n"
    "    try:\n"
    "        p2 = te.get_Parameter(DB.BuiltInParameter.ALL_MODEL_TYPE_NAME)\n"
    "        methods['ALL_MODEL_TYPE_NAME'] = p2.AsString() if p2 else None\n"
    "    except Exception as e: methods['ALL_MODEL_TYPE_NAME'] = 'ERR:'+str(e)[:30]\n"
    "    # Способ 4: DATUM_TEXT\n"
    "    try: methods['te_str'] = str(te)[:50]\n"
    "    except: methods['te_str'] = '?'\n"
    "    print(json.dumps(methods))\n"
)

body = json.dumps({
    "jsonrpc": "2.0", "id": 1, "method": "tools/call",
    "params": {"name": "execute_revit_code", "arguments": {"code": code}}
}).encode()
req = urllib.request.Request(
    "http://localhost:8000/mcp", data=body,
    headers={"Content-Type": "application/json", "Accept": "application/json"}
)
with urllib.request.urlopen(req, timeout=30) as r:
    d = json.loads(r.read())
    print(d["result"]["content"][0]["text"][:600])
