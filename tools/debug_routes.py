import urllib.request, json

BASE = "http://localhost:48884/revit_mcp"

def revit_post(endpoint, data):
    body = json.dumps(data).encode("utf-8")
    req = urllib.request.Request(BASE + endpoint, data=body,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))

# 1. Проверяем что list_category_parameters теперь работает
print("=== list_category_parameters ===")
r = revit_post("/list_category_parameters/", {"category_name": "Walls"})
if isinstance(r, dict) and r.get("status") == "success":
    params = r.get("parameters", [])
    print("PASS: {} параметров. Первые 3:".format(len(params)))
    for p in params[:3]:
        print("  -", p.get("name", "?"), ":", p.get("data_type", "?"))
else:
    print("FAIL:", r)

# 2. Проверяем color_splash на маленькой категории - Doors
print("\n=== color_splash Doors ===")
r = revit_post("/color_splash/", {"category_name": "Doors", "parameter_name": "Family"})
print("Response:", json.dumps(r, ensure_ascii=False)[:300])

# 3. Проверяем clear_colors
print("\n=== clear_colors Doors ===")
r = revit_post("/clear_colors/", {"category_name": "Doors"})
print("Response:", json.dumps(r, ensure_ascii=False)[:300])
