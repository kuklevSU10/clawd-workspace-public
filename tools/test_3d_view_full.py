import urllib.request, json, time

t0 = time.time()
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"get_revit_view","arguments":{"view_name":"{3D}"}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
with urllib.request.urlopen(req, timeout=90) as r:
    d = json.loads(r.read())
    elapsed = round(time.time()-t0, 1)
    c = d["result"]["content"][0]
    print("Elapsed:", elapsed, "s | IsError:", d["result"].get("isError"))
    print("Content type:", c.get("type"))
    # if text, print full text; if image, print size
    if c.get("type") == "image":
        import base64
        img = base64.b64decode(c["data"])
        print("IMAGE SIZE:", len(img), "bytes — SUCCESS")
    else:
        print("TEXT:", c.get("text","")[:300])
