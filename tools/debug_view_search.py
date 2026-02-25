import urllib.request, json

# Симулируем точно get_view поиск
code = (
    "import json\n"
    "from urllib import unquote\n"
    # Входное имя как из URL
    "url_param = '01%20%D0%AD%D1%82%D0%B0%D0%B6%20%2B0%2C000'\n"
    "decoded = unquote(url_param)\n"
    "view_name_search = decoded.strip() if isinstance(decoded, unicode) else decoded.decode('utf-8').strip()\n"
    # Поиск
    "all_views = list(DB.FilteredElementCollector(doc).OfClass(DB.View).ToElements())\n"
    "found = []\n"
    "not_found = []\n"
    "for view in all_views[:30]:\n"
    "    try:\n"
    "        raw = view.Name\n"
    "        if isinstance(raw, unicode): n = raw.strip()\n"
    "        else: n = raw.decode('utf-8').strip()\n"
    "        match = (n == view_name_search)\n"
    "        if match: found.append({'name': n, 'type': str(view.ViewType)})\n"
    "        # Также проверяем repr сравнение\n"
    "        if n[:8] == view_name_search[:8]: not_found.append({'name': n, 'len': len(n), 'repr': repr(n[:10])})\n"
    "    except: pass\n"
    "print(json.dumps({'decoded': decoded, 'search': view_name_search, 'found': found, 'partial_match': not_found[:5]}))\n"
)
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"execute_revit_code","arguments":{"code":code}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
with urllib.request.urlopen(req, timeout=30) as r:
    d = json.loads(r.read())
    print(d["result"]["content"][0]["text"])
