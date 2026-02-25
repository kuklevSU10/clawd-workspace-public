import urllib.request, json

code = (
    "import json\n"
    "target = '01 \\u042d\\u0442\\u0430\\u0436 +0,000'\n"
    "all_views = list(DB.FilteredElementCollector(doc).OfClass(DB.View).ToElements())\n"
    "total = len(all_views)\n"
    "found_idx = -1\n"
    "found_name = None\n"
    "for i, view in enumerate(all_views):\n"
    "    try:\n"
    "        raw = view.Name\n"
    "        n = raw.strip() if isinstance(raw, unicode) else raw.decode('utf-8', errors='replace').strip()\n"
    "        if n == target:\n"
    "            found_idx = i\n"
    "            found_name = n\n"
    "            break\n"
    "    except: pass\n"
    "# Первые 5 имён\n"
    "first5 = []\n"
    "for v in all_views[:5]:\n"
    "    try:\n"
    "        r = v.Name\n"
    "        first5.append(r.strip() if isinstance(r, unicode) else r.decode('utf-8','replace').strip())\n"
    "    except Exception as e: first5.append('ERR:'+str(e)[:20])\n"
    "print(json.dumps({'total_views': total, 'found_at': found_idx, 'found_name': found_name, 'first5': first5}))\n"
)
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"execute_revit_code","arguments":{"code":code}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
with urllib.request.urlopen(req, timeout=30) as r:
    d = json.loads(r.read())
    parsed = json.loads(d["result"]["content"][0]["text"])
    print("Total views:", parsed["total_views"])
    print("Found at index:", parsed["found_at"])
    print("Found name:", parsed.get("found_name"))
    print("First 5 names:", [n[:30] for n in parsed["first5"]])
