import urllib.request, json

BASE = "http://localhost:8000/mcp"

def mcp(name, args={}, timeout=60):
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
        "params":{"name":name,"arguments":args}}).encode()
    req = urllib.request.Request(BASE, data=body,
        headers={"Content-Type":"application/json","Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    c = d["result"]["content"][0]
    return d["result"].get("isError",False), c.get("text","")

# bim_volumes - check raw response
print("=== bim_volumes(level) raw ===")
err, txt = mcp("bim_volumes", {"group_by": "level"})
print("isError:", err)
print("first 300 chars:", txt[:300])

print("\n=== bim_volumes() no args ===")
err2, txt2 = mcp("bim_volumes", {})
print("isError:", err2)
print("first 300 chars:", txt2[:300])

# bim_to_vor
print("\n=== bim_to_vor raw ===")
err3, txt3 = mcp("bim_to_vor", {"mapping": "default"})
print("isError:", err3)
print("first 300 chars:", txt3[:300])
