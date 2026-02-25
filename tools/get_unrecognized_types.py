import urllib.request, json, sys

body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
    "params":{"name":"bim_catalog","arguments":{"include_unrecognized":True}}}).encode()
req = urllib.request.Request("http://localhost:8000/mcp", data=body,
    headers={"Content-Type":"application/json","Accept":"application/json"})
with urllib.request.urlopen(req, timeout=300) as r:
    d = json.loads(r.read())
    content = d["result"]["content"][0].get("text","")
    
try:
    data = json.loads(content)
    unrecognized = data.get("unrecognized_types", [])
    print(f"Total unrecognized: {len(unrecognized)}")
    # Save to file
    with open("C:/Users/kuklev.d.s/clawd/projects/revit-openclaw/bim-semantic-layer/unrecognized_types.json", "w", encoding="utf-8") as f:
        json.dump({"unrecognized": unrecognized, "count": len(unrecognized)}, f, ensure_ascii=False, indent=2)
    print("Saved to unrecognized_types.json")
    # Print sample
    for t in unrecognized[:20]:
        print(f"  {t.get('category','?')}: {t.get('type','?')}")
except Exception as e:
    print(f"Error parsing: {e}")
    print("Raw:", content[:500])
