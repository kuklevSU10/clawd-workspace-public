import urllib.request, json, time

t0 = time.time()
body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"get_revit_view","arguments":{"view_name":"{3D}"}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read())
        t = d["result"]["content"][0]["text"]
        is_err = d["result"].get("isError", False)
        print("Elapsed:", round(time.time()-t0,1),"s")
        print("IsError:", is_err)
        if not is_err:
            print("Type:", d["result"]["content"][0]["type"])
            # If it's an image, it should have type=image
            print("SUCCESS: view exported")
        else:
            print("Error:", t[:200])
except Exception as e:
    print("Elapsed:", round(time.time()-t0,1),"s")
    print("Error:", e)
