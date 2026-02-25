import urllib.request, json, urllib.error

code = r"""import json
import clr
clr.AddReference('RevitAPI')
from Autodesk.Revit import DB

FT = 304.8
result = {"levels": [], "element_counts_by_level": {}}

# Get all levels
levels = DB.FilteredElementCollector(doc).OfClass(DB.Level).ToElements()
for lv in sorted(levels, key=lambda x: x.Elevation):
    elev_mm = round(lv.Elevation * FT)
    elev_m = round(lv.Elevation * FT / 1000.0, 3)
    underground = elev_mm < 0
    result["levels"].append({
        "id": lv.Id.IntegerValue,
        "name": lv.Name,
        "elevation_mm": elev_mm,
        "elevation_m": elev_m,
        "underground": underground
    })

# Count elements per level for key categories
cats = {
    "Walls": DB.BuiltInCategory.OST_Walls,
    "Columns": DB.BuiltInCategory.OST_StructuralColumns,
    "Floors": DB.BuiltInCategory.OST_Floors
}

for cat_name, cat_bic in cats.items():
    elems = DB.FilteredElementCollector(doc).OfCategory(cat_bic).WhereElementIsNotElementType().ToElements()
    for e in elems:
        # Try LEVEL_PARAM, then base constraint for walls, then SCHEDULE_LEVEL_PARAM
        level_id = -1
        level_name = "Unknown"
        for bp in [DB.BuiltInParameter.WALL_BASE_CONSTRAINT,
                    DB.BuiltInParameter.SCHEDULE_LEVEL_PARAM,
                    DB.BuiltInParameter.FAMILY_LEVEL_PARAM,
                    DB.BuiltInParameter.LEVEL_PARAM]:
            p = e.get_Parameter(bp)
            if p and p.HasValue:
                lid = p.AsElementId()
                if lid.IntegerValue > 0:
                    lv_elem = doc.GetElement(lid)
                    if lv_elem:
                        level_id = lid.IntegerValue
                        level_name = lv_elem.Name
                        break

        key = str(level_id) + "|" + level_name
        if key not in result["element_counts_by_level"]:
            result["element_counts_by_level"][key] = {"level_id": level_id, "level_name": level_name, "Walls": 0, "Columns": 0, "Floors": 0}
        result["element_counts_by_level"][key][cat_name] += 1

print(json.dumps(result))
"""

payload = json.dumps({"code": code}).encode()
req = urllib.request.Request("http://localhost:48884/revit_mcp/execute_code/",
    data=payload, headers={"Content-Type": "application/json"}, method="POST")
try:
    with urllib.request.urlopen(req, timeout=120) as r:
        resp = json.loads(r.read())
    if resp.get("status") == "success":
        data = json.loads(resp["output"])
        
        print("\n=== ALL LEVELS ===", flush=True)
        for lv in data.get("levels", []):
            tag = " [UNDERGROUND]" if lv["underground"] else ""
            print(f"  id={lv['id']} name={lv['name']} elev={lv['elevation_m']}m ({lv['elevation_mm']}mm){tag}", flush=True)
        
        print("\n=== ELEMENTS BY LEVEL ===", flush=True)
        for key, counts in sorted(data.get("element_counts_by_level", {}).items()):
            total = counts["Walls"] + counts["Columns"] + counts["Floors"]
            print(f"  {counts['level_name']} (id={counts['level_id']}): Walls={counts['Walls']} Columns={counts['Columns']} Floors={counts['Floors']} Total={total}", flush=True)
        
        with open(r"C:\Users\kuklev.d.s\clawd\projects\bim-vor\results\diagnostic_levels.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print("\nSAVED to diagnostic_levels.json", flush=True)
    else:
        print("ERROR:", resp.get("error","?")[:500], flush=True)
except urllib.error.HTTPError as e:
    print("HTTP error:", e.read().decode("utf-8","replace")[:500], flush=True)
except Exception as ex:
    print("Exception:", ex, flush=True)
