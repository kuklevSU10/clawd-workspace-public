import urllib.request, json

def call(name, args={}, timeout=180):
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

print("Тест color_splash (может занять 1-2 мин для 18992 стен)...", flush=True)
err, r = call("color_splash", {"category_name": "Walls", "parameter_name": "Family"}, timeout=180)
if err:
    print("FAIL isError:", str(r)[:200])
elif isinstance(r, dict) and r.get("status") == "error":
    print("FAIL error:", r.get("message","?"))
elif isinstance(r, str) and "not found" in r.lower():
    print("FAIL not found:", r[:150])
else:
    print("PASS color_splash:", str(r)[:300])

print("\nТест clear_colors...", flush=True)
err, r = call("clear_colors", {"category_name": "Walls"}, timeout=180)
if err:
    print("FAIL isError:", str(r)[:200])
elif isinstance(r, dict) and r.get("status") == "error":
    print("FAIL error:", r.get("message","?"))
elif isinstance(r, str) and "not found" in r.lower():
    print("FAIL not found:", r[:150])
else:
    print("PASS clear_colors:", str(r)[:200])
