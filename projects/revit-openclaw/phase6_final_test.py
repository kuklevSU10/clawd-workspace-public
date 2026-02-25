# -*- coding: utf-8 -*-
"""Phase 6 Final - E2E test with correct parameters."""
import urllib.request, json, time, os

BASE = "http://localhost:8000"
RESULTS = []

def call_tool(name, args=None):
    payload = {"jsonrpc":"2.0","id":1,"method":"tools/call",
               "params":{"name":name,"arguments":args or {}}}
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(BASE+"/mcp", data=body,
        headers={"Content-Type":"application/json","Accept":"application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.loads(r.read().decode("utf-8"))
        content = data.get("result",{}).get("content",[])
        is_err = data.get("result",{}).get("isError",False)
        text = content[0].get("text","") if content else ""
        if is_err:
            return False, text[:300]
        try:
            return True, json.loads(text)
        except Exception:
            return True, text[:300]
    except Exception as e:
        return False, str(e)[:200]

def test(group, tool, args=None, check_key=None, label=None):
    name = label or tool
    ok, result = call_tool(tool, args)
    status = "PASS" if ok else "FAIL"
    detail = ""
    if ok and check_key and isinstance(result, dict):
        if check_key not in result:
            status = "WARN"
            detail = "missing '{}' keys={}".format(check_key, list(result.keys())[:5])
        else:
            v = result[check_key]
            detail = "{}={}".format(check_key, repr(v)[:60] if not isinstance(v,(list,dict)) else "{} items".format(len(v)))
    elif ok:
        detail = str(list(result.keys())[:4]) if isinstance(result,dict) else str(result)[:80]
    else:
        detail = str(result)[:150]
    RESULTS.append((group, name, status, detail))
    print("[{}] {}/{}: {}".format(status, group, name, detail), flush=True)
    return ok, result

print("="*65)
print("PHASE 6 FINAL E2E - ALL TOOLS")
print("="*65)

# ── G1: Model Status ─────────────────────────────────────────────
print("\n--- G1: Status & Model ---")
test("G1", "get_revit_status")
ok_mi, mi = test("G1", "get_revit_model_info", check_key="element_summary")
ok_ll, lv = test("G1", "list_levels", check_key="levels")

# ── G2: Views ────────────────────────────────────────────────────
print("\n--- G2: Views ---")
ok_rv, rv = test("G2", "list_revit_views", check_key="views_by_type")
test("G2", "get_current_view_info", check_key="view_info")

# Get first available view name
view_name = None
if ok_rv and isinstance(rv, dict):
    for vtype, views in rv.get("views_by_type", {}).items():
        if views and isinstance(views, list) and views[0]:
            view_name = views[0] if isinstance(views[0], str) else None
            if view_name:
                break
if view_name:
    test("G2", "get_revit_view", {"view_name": view_name}, label="get_revit_view(named)")
else:
    RESULTS.append(("G2","get_revit_view","SKIP","no view name"))
    print("[SKIP] G2/get_revit_view", flush=True)

# ── G3: Families ─────────────────────────────────────────────────
print("\n--- G3: Families ---")
test("G3", "list_family_categories", check_key="categories")
test("G3", "list_families", {"category": "Doors"}, check_key="families")

# ── G4: Catalog ──────────────────────────────────────────────────
print("\n--- G4: Catalog ---")
ok_cat, cat = test("G4", "bim_catalog",
    {"categories": ["Walls","Floors","Columns","Doors","Windows"]},
    check_key="Walls")

# Get instance ID of first wall via execute_revit_code
catalog_json = json.dumps(cat) if ok_cat and isinstance(cat,dict) else None
elem_id = None
_code = (
    "import json\n"
    "walls = list(DB.FilteredElementCollector(doc)"
    ".OfCategory(DB.BuiltInCategory.OST_Walls)"
    ".WhereElementIsNotElementType())\n"
    "print(json.dumps({'wall_id': walls[0].Id.IntegerValue if walls else None}))\n"
)
_ok, _r = call_tool("execute_revit_code", {"code": _code})
if _ok and isinstance(_r, dict) and _r.get("wall_id"):
    elem_id = _r["wall_id"]
    print("  -> found wall elem_id:", elem_id)

# ── G5: Volumes ───────────────────────────────────────────────────
print("\n--- G5: Volumes ---")
ok_vol, vol = test("G5", "bim_volumes", {"categories":["Walls","Floors"]}, check_key="Walls")

# ── G6: Search & Inspect ─────────────────────────────────────────
print("\n--- G6: Search & Inspect ---")
test("G6", "bim_search", {"category":"Walls","filters":[]}, check_key="elements")
test("G6", "bim_query", {"query":"монолитные стены"}, check_key="query")
test("G6", "get_current_view_elements", {}, check_key="elements")
test("G6", "list_category_parameters", {"category_name":"Walls"}, check_key="parameters")
if elem_id:
    test("G6", "bim_inspect", {"element_id": elem_id}, check_key="element_id")
else:
    RESULTS.append(("G6","bim_inspect","SKIP","no elem_id"))
    print("[SKIP] G6/bim_inspect", flush=True)

# ── G7: Analytics ────────────────────────────────────────────────
print("\n--- G7: Analytics ---")
test("G7", "bim_summary", {"group_by":"category"}, check_key="structural")
test("G7", "bim_summary", {"group_by":"level"}, label="bim_summary(level)")
test("G7", "bim_audit", check_key="issues")
test("G7", "bim_report", check_key="report")

# ── G8: VOR / Tender ─────────────────────────────────────────────
print("\n--- G8: VOR / Tender ---")
ok_vor, vor_res = test("G8", "bim_vor_generate", check_key="positions")
vor_sample = json.dumps([
    {"name": "Кирпичная кладка стен", "unit": "м2", "volume": 1500},
    {"name": "Монолитные перекрытия", "unit": "м3", "volume": 300},
])
test("G8", "vor_vs_bim", {"vor_data": vor_sample}, check_key="matches")

# ── G9: Linked Files ─────────────────────────────────────────────
print("\n--- G9: Linked Files ---")
ok_lf, lf = test("G9", "list_linked_files", check_key="links")
link_title = None
if ok_lf and isinstance(lf, dict):
    ll = lf.get("links", [])
    if ll and isinstance(ll[0], dict):
        link_title = ll[0].get("name") or ll[0].get("title")
if link_title:
    test("G9", "bim_catalog_linked",
         {"link_title": link_title, "categories": "all"},
         label="bim_catalog_linked")
else:
    RESULTS.append(("G9","bim_catalog_linked","SKIP","no loaded links"))
    print("[SKIP] G9/bim_catalog_linked", flush=True)

# ── G10: Export ──────────────────────────────────────────────────
print("\n--- G10: Export ---")
out = r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\phase6_export.xlsx"
if catalog_json:
    ok_ex, ex_r = test("G10", "bim_export_excel",
        {"data": catalog_json, "output_path": out},
        check_key="path")
    if ok_ex:
        print("  -> file exists:", os.path.exists(out), flush=True)
else:
    RESULTS.append(("G10","bim_export_excel","SKIP","no catalog data"))
    print("[SKIP] G10/bim_export_excel", flush=True)

# ── G11: Code Execution & Coloring ──────────────────────────────
print("\n--- G11: Code Execution & Coloring ---")
code = (
    "import json\n"
    "walls = list(DB.FilteredElementCollector(doc)"
    ".OfCategory(DB.BuiltInCategory.OST_Walls)"
    ".WhereElementIsNotElementType())\n"
    "print(json.dumps({'wall_count':len(walls),'doc':doc.Title[:30]}))\n"
)
ok_ex, ex_r = test("G11", "execute_revit_code", {"code": code})
if ok_ex and isinstance(ex_r, dict) and "wall_count" in ex_r:
    print("  -> wall_count:", ex_r["wall_count"], "doc:", ex_r.get("doc","?")[:30], flush=True)

test("G11", "color_splash", {"category_name":"Walls","parameter_name":"Family"}, check_key="colored_count")
test("G11", "clear_colors", {"category_name":"Walls"}, check_key="cleared_count")

# ── Summary ──────────────────────────────────────────────────────
print()
print("="*65)
print("FINAL SUMMARY")
print("="*65)
counts = {}
for g,t,s,d in RESULTS:
    counts[s] = counts.get(s,0)+1

print("Total: {} | PASS: {} | FAIL: {} | WARN: {} | SKIP: {}".format(
    len(RESULTS), counts.get("PASS",0), counts.get("FAIL",0),
    counts.get("WARN",0), counts.get("SKIP",0)))

for label in ("FAIL","WARN"):
    items = [(g,t,d) for g,t,s,d in RESULTS if s==label]
    if items:
        print("\n{}S:".format(label))
        for g,t,d in items:
            print("  {}/{}: {}".format(g,t,d))

report = {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
          "results": [{"group":g,"tool":t,"status":s,"detail":d} for g,t,s,d in RESULTS],
          "summary": counts}
with open(r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\phase6_results.json","w",encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("\nSaved: phase6_results.json")
