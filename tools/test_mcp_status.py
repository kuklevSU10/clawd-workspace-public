import urllib.request, json

body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"get_revit_status","arguments":{}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
try:
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read()
        print("Raw len:", len(raw))
        print("Raw:", raw[:300])
        d = json.loads(raw)
        t = d["result"]["content"][0]["text"]
        print("Text:", t[:200])
        info = json.loads(t) if t.strip().startswith("{") else t
        print("Status:", info)
except Exception as e:
    print("Error:", e)
