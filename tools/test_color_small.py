import urllib.request, json

def call(name, args={}, timeout=60):
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
        "params":{"name":name,"arguments":args}}).encode()
    req = urllib.request.Request("http://localhost:8000/mcp", data=body,
        headers={"Content-Type":"application/json","Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
        text = d["result"]["content"][0]["text"]
        is_err = d["result"].get("isError", False)
        try:
            return is_err, json.loads(text)
        except Exception:
            return is_err, text

# Floors: 15 элементов — быстрый тест
print("color_splash Floors (15 эл.)...", flush=True)
err, r = call("color_splash", {"category_name": "Floors", "parameter_name": "Family"}, timeout=60)
print("FAIL" if (err or (isinstance(r,str) and "not found" in r)) else "PASS", str(r)[:200])

print("clear_colors Floors...", flush=True)
err, r = call("clear_colors", {"category_name": "Floors"}, timeout=60)
print("FAIL" if (err or (isinstance(r,str) and "not found" in r)) else "PASS", str(r)[:200])

# Для Walls — определяем сколько времени на самом деле нужно
print("\nlist_category_parameters Walls (должен быть быстрым)...", flush=True)
err, r = call("list_category_parameters", {"category_name": "Walls"}, timeout=30)
if isinstance(r, dict) and "parameters" in r:
    print("PASS: {} params".format(len(r["parameters"])))
else:
    print("result:", str(r)[:200])
