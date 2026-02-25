import urllib.request, json

BASE = "http://localhost:8000/mcp"

def mcp_raw(name, args={}, timeout=20):
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
        "params":{"name":name,"arguments":args}}).encode()
    req = urllib.request.Request(BASE, data=body,
        headers={"Content-Type":"application/json","Accept":"application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())

# Test 1: vor_excel_preview full response
print("=== vor_excel_preview full response ===")
d = mcp_raw("vor_excel_preview", 
    {"vor_file": r"C:\Users\kuklev.d.s\clawd\tools\test_vor_sample.xlsx"})
print(json.dumps(d["result"]["content"][0], ensure_ascii=False, indent=2)[:600])

print("\n=== Check test Excel exists ===")
import os
path = r"C:\Users\kuklev.d.s\clawd\tools\test_vor_sample.xlsx"
print("Exists:", os.path.exists(path))
if os.path.exists(path):
    import openpyxl
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    print("Sheet:", ws.title)
    print("Dimensions:", ws.dimensions)
    for row in ws.iter_rows(max_row=8, values_only=True):
        print(" ", row)
