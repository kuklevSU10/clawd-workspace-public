import urllib.request, json

BASE = "http://localhost:8000"

def call(name, args={}):
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
        "params":{"name":name,"arguments":args}}).encode()
    req = urllib.request.Request(BASE+"/mcp", data=body,
        headers={"Content-Type":"application/json","Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.loads(r.read())
        text = d["result"]["content"][0]["text"]
        is_err = d["result"].get("isError", False)
        try:
            return is_err, json.loads(text)
        except Exception:
            return is_err, text[:300]

# 1. bim_search with filters=[]
err, r = call("bim_search", {"category": "Walls", "filters": []})
print("bim_search:", "FAIL" if err else "PASS", "keys:", list(r.keys())[:4] if isinstance(r,dict) else str(r)[:100])

# 2. bim_inspect with real wall instance ID
err, r = call("bim_inspect", {"element_id": 440755})
print("bim_inspect:", "FAIL" if err else "PASS", "keys:", list(r.keys())[:4] if isinstance(r,dict) else str(r)[:100])

# 3. color_splash with parameter_name="Family"
err, r = call("color_splash", {"category_name": "Walls", "parameter_name": "Family"})
print("color_splash:", "FAIL" if err else "PASS", str(r)[:150])

# 4. bim_catalog_linked with categories="all"
err2, lf = call("list_linked_files", {})
links = lf.get("links", []) if isinstance(lf, dict) else []
if links:
    ltitle = links[0].get("name") or links[0].get("title", "")
    err, r = call("bim_catalog_linked", {"link_title": ltitle, "categories": "all"})
    print("bim_catalog_linked:", "FAIL" if err else "PASS",
          "keys:", list(r.keys())[:4] if isinstance(r,dict) else str(r)[:150])
else:
    print("bim_catalog_linked: SKIP (no links)")

# 5. bim_summary - check structural key
err, summary = call("bim_summary", {"group_by": "category"})
print("bim_summary structural:", "PASS" if (not err and "structural" in summary) else "WARN",
      "keys:", list(summary.keys())[:5] if isinstance(summary,dict) else str(summary)[:100])
if isinstance(summary, dict) and "structural" in summary:
    print("  structural sub-keys:", list(summary["structural"].keys())[:5])
