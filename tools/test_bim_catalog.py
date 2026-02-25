import urllib.request, json, time

t0 = time.time()
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"bim_catalog","arguments":{}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
try:
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.loads(r.read())
        t = d["result"]["content"][0]["text"]
        print("Elapsed:", round(time.time()-t0, 1), "s")
        data = json.loads(t)
        cats = data.get("categories", [])
        print("Categories:", len(cats), "| First 3:", [c.get("name","?") for c in cats[:3]])
except Exception as e:
    print("Elapsed:", round(time.time()-t0, 1), "s")
    print("Error:", e)
