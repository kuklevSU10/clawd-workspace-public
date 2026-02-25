import urllib.request, json

routes = [("POST","color_splash"), ("POST","clear_colors"), ("POST","list_category_parameters")]
data = json.dumps({"category_name": "Walls"}).encode()

for method, name in routes:
    url = "http://localhost:48884/revit_mcp/{}/".format(name)
    req = urllib.request.Request(url, data=data, method="POST",
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=3) as r:
            print("OK  ", name)
    except urllib.error.HTTPError as e:
        b = e.read().decode()
        if "does not exits" in b:
            print("MISS", name)
        else:
            print("ERR ", name, b[:60])
    except Exception as e:
        err = str(e).lower()
        if "timed out" in err:
            print("TIMEOUT(registered!)", name)
        else:
            print("CONN", name, str(e)[:40])
