import urllib.request, json, time

BASE = "http://localhost:8000/mcp"

def mcp(name, args={}, timeout=60):
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
        "params":{"name":name,"arguments":args}}).encode()
    req = urllib.request.Request(BASE, data=body,
        headers={"Content-Type":"application/json","Accept":"application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    e = round(time.time()-t0, 1)
    c = d["result"]["content"][0]
    return e, d["result"].get("isError",False), c.get("text","")

# S06 retest
print("S06 bim_volumes(level)...")
e, err, txt = mcp("bim_volumes", {"group_by":"level"})
p = json.loads(txt) if txt.strip().startswith("{") else {}
print("  PASS" if not err and len(p)>0 else "  FAIL", f"{e}s, {len(p)} cats")

# S07 retest
print("S07 bim_vor_generate...")
e, err, txt = mcp("bim_vor_generate", {"mapping":"default"}, timeout=120)
p = json.loads(txt) if txt.strip().startswith("{") or txt.strip().startswith("[") else {}
print("  PASS" if not err and len(txt)>50 else "  FAIL", f"{e}s", txt[:150] if err else "")
