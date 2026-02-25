import urllib.request, json, time, base64

t0 = time.time()
view_name = "01 \u042d\u0442\u0430\u0436 +0,000"  # "01 Этаж +0,000"
print("Testing view:", view_name)

body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"get_revit_view","arguments":{"view_name":view_name}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
with urllib.request.urlopen(req, timeout=120) as r:
    d = json.loads(r.read())
    elapsed = round(time.time()-t0, 1)
    c = d["result"]["content"][0]
    is_err = d["result"].get("isError", False)
    print("Elapsed:", elapsed, "s | IsError:", is_err)
    print("Content type:", c.get("type"))
    if c.get("type") == "image":
        img = base64.b64decode(c["data"])
        print("IMAGE SIZE:", len(img), "bytes — SUCCESS!")
        # save to verify
        with open("C:/Users/kuklev.d.s/clawd/tools/test_view_output.png", "wb") as f:
            f.write(img)
        print("Saved to: tools/test_view_output.png")
    else:
        print("TEXT:", c.get("text","")[:400])
