import urllib.request, json, urllib.error

code = r"""import json
import clr
clr.AddReference('RevitAPI')
from Autodesk.Revit import DB

FT3 = 0.028316846592

result = {"linked_files": [], "host_walls_250": []}

# Linked files
links = DB.FilteredElementCollector(doc).OfClass(DB.RevitLinkInstance).ToElements()
for link in links:
    link_doc = link.GetLinkDocument()
    if link_doc is None:
        result["linked_files"].append({"name": link.Name, "loaded": False})
        continue
    
    elem_count = DB.FilteredElementCollector(link_doc).WhereElementIsNotElementType().GetElementCount()
    
    # Check 250mm walls in link
    walls_250 = []
    try:
        walls = DB.FilteredElementCollector(link_doc).OfCategory(
            DB.BuiltInCategory.OST_Walls).WhereElementIsNotElementType().ToElements()
        for w in walls:
            wp = w.get_Parameter(DB.BuiltInParameter.WALL_ATTR_WIDTH_PARAM)
            if wp and wp.HasValue:
                width_mm = round(wp.AsDouble() * 304.8)
                if 230 <= width_mm <= 270:
                    te = link_doc.GetElement(w.GetTypeId())
                    np = te.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM) if te else None
                    nm = np.AsString() if (np and np.HasValue) else "Unknown"
                    vp = w.get_Parameter(DB.BuiltInParameter.HOST_VOLUME_COMPUTED)
                    vol = vp.AsDouble() * FT3 if (vp and vp.HasValue) else 0.0
                    walls_250.append({"type": nm, "vol_m3": round(vol, 3), "width_mm": width_mm, "id": w.Id.IntegerValue})
    except:
        pass
    
    result["linked_files"].append({
        "name": link_doc.Title,
        "loaded": True,
        "element_count": elem_count,
        "walls_250_count": len(walls_250),
        "walls_250_vol": round(sum(w["vol_m3"] for w in walls_250), 3),
        "walls_250_sample": walls_250[:10]
    })

# Host - all walls with width 230-270mm across all levels
try:
    walls = DB.FilteredElementCollector(doc).OfCategory(
        DB.BuiltInCategory.OST_Walls).WhereElementIsNotElementType().ToElements()
    for w in walls:
        wp = w.get_Parameter(DB.BuiltInParameter.WALL_ATTR_WIDTH_PARAM)
        if wp and wp.HasValue:
            width_mm = round(wp.AsDouble() * 304.8)
            if 230 <= width_mm <= 270:
                te = doc.GetElement(w.GetTypeId())
                np = te.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM) if te else None
                nm = np.AsString() if (np and np.HasValue) else "Unknown"
                lp = w.get_Parameter(DB.BuiltInParameter.WALL_BASE_CONSTRAINT)
                level_id = lp.AsElementId().IntegerValue if (lp and lp.HasValue) else -1
                lv = doc.GetElement(lp.AsElementId()) if (lp and lp.HasValue) else None
                level_name = lv.Name if lv else "Unknown"
                vp = w.get_Parameter(DB.BuiltInParameter.HOST_VOLUME_COMPUTED)
                vol = vp.AsDouble() * FT3 if (vp and vp.HasValue) else 0.0
                result["host_walls_250"].append({
                    "id": w.Id.IntegerValue, "type": nm,
                    "level_id": level_id, "level_name": level_name,
                    "vol_m3": round(vol, 3), "width_mm": width_mm
                })
except Exception as e:
    result["host_walls_250_error"] = str(e)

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
        
        print("\n=== LINKED FILES ===", flush=True)
        for lf in data.get("linked_files", []):
            print(f"  {lf['name']}: loaded={lf.get('loaded')} elems={lf.get('element_count',0)} walls_250={lf.get('walls_250_count',0)} ({lf.get('walls_250_vol',0)} m3)", flush=True)
            if lf.get("walls_250_sample"):
                for s in lf["walls_250_sample"]:
                    print(f"    sample: type={s['type']} vol={s['vol_m3']} w={s['width_mm']}mm id={s.get('id','?')}", flush=True)
        
        print("\n=== HOST WALLS 230-270mm (ALL LEVELS) ===", flush=True)
        host_walls = data.get("host_walls_250", [])
        print(f"Total: {len(host_walls)} walls, {round(sum(w['vol_m3'] for w in host_walls),3)} m3", flush=True)
        for w in host_walls:
            print(f"  id={w['id']} type={w['type']} level={w['level_name']} vol={w['vol_m3']} width={w['width_mm']}mm", flush=True)
        
        if data.get("host_walls_250_error"):
            print(f"\nHOST ERROR: {data['host_walls_250_error']}", flush=True)
        
        with open(r"C:\Users\kuklev.d.s\clawd\projects\bim-vor\results\diagnostic_walls_250.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print("\nSAVED to diagnostic_walls_250.json", flush=True)
    else:
        print("ERROR:", resp.get("error","?")[:500], flush=True)
except urllib.error.HTTPError as e:
    print("HTTP error:", e.read().decode("utf-8","replace")[:500], flush=True)
except Exception as ex:
    print("Exception:", ex, flush=True)
