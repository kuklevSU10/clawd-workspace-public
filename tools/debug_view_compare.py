import urllib.request, json

# Проверяем точно то же что делает get_view в pyRevit Routes
code = (
    "import json\n"
    "from urllib import unquote\n"
    # Симулируем входную строку из bottle (unicode с encoded chars)
    "url_param = u'01%20%D0%AD%D1%82%D0%B0%D0%B6%20%2B0%2C000'\n"
    # Наш фикс
    "_bytes = unquote(url_param.encode('ascii', 'replace'))\n"
    "view_name = _bytes.decode('utf-8') if isinstance(_bytes, str) else _bytes\n"
    "view_name = view_name.strip()\n"
    # Ищем все 110 видов и пробуем get_element_name
    "all_views = list(DB.FilteredElementCollector(doc).OfClass(DB.View).ToElements())\n"
    "found = []\n"
    "not_found = []\n"
    "for v in all_views:\n"
    "    try:\n"
    "        # Способ 1: v.Name\n"
    "        raw = v.Name\n"
    "        if isinstance(raw, unicode): n = raw.strip()\n"
    "        else: n = raw.decode('utf-8').strip()\n"
    "        eq = (n == view_name)\n"
    "        if eq: found.append({'n': n, 'type': str(v.ViewType)})\n"
    "        elif n.startswith(u'01'): not_found.append({'n': n[:40], 'eq': eq, "
    "'len_n': len(n), 'len_vn': len(view_name), 'n_repr': repr(n[:15]), 'vn_repr': repr(view_name[:15])})\n"
    "    except Exception as e:\n"
    "        pass\n"
    "print(json.dumps({'view_name': view_name, 'found': found, 'starts_01': not_found[:5]}))\n"
)
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"execute_revit_code","arguments":{"code":code}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
with urllib.request.urlopen(req, timeout=30) as r:
    d = json.loads(r.read())
    parsed = json.loads(d["result"]["content"][0]["text"])
    print("Search target:", parsed["view_name"])
    print("Found:", parsed["found"])
    print("Views starting '01':", parsed["starts_01"])
