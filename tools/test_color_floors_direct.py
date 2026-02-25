import urllib.request, json, time

BASE = "http://localhost:48884/revit_mcp"

def revit_post(endpoint, data, timeout=90):
    body = json.dumps(data).encode("utf-8")
    req = urllib.request.Request(BASE + endpoint, data=body,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        return json.loads(raw.decode("utf-8"))

# Test color_splash Floors directly (small category = quick)
print("color_splash Floors (2236 elements)...", flush=True)
t = time.time()
r = revit_post("/color_splash/", {"category_name": "Floors", "parameter_name": "Family"}, timeout=90)
elapsed = time.time() - t
print("Elapsed: {:.1f}s".format(elapsed))
print("Result:", json.dumps(r, ensure_ascii=False)[:400])

print("\nclear_colors Floors...", flush=True)
r = revit_post("/clear_colors/", {"category_name": "Floors"}, timeout=90)
print("Result:", json.dumps(r, ensure_ascii=False)[:300])
