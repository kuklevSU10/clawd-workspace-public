# -*- coding: utf-8 -*-
"""Phase 6 - E2E tests, urllib transport."""
import urllib.request, json, time

BASE = "http://localhost:8000"
RESULTS = []

def call_tool(name, args=None):
    payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": name, "arguments": args or {}}}
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(BASE + "/mcp", data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.loads(r.read().decode("utf-8"))
        if "result" in data:
            content = data["result"].get("content", [])
            is_err = data["result"].get("isError", False)
            text = content[0].get("text", "") if content else ""
            if is_err:
                return False, text[:300]
            try:
                return True, json.loads(text)
            except Exception:
                return True, text[:300]
        return False, str(data.get("error", data))[:200]
    except Exception as e:
        return False, str(e)[:200]

def test(group, tool, args=None, check_key=None):
    ok, result = call_tool(tool, args)
    status = "PASS" if ok else "FAIL"
    detail = ""
    if ok and check_key and isinstance(result, dict):
        if check_key not in result:
            status = "WARN"
            detail = "missing '{}' keys={}".format(check_key, list(result.keys())[:5])
        else:
            v = result[check_key]
            if isinstance(v, (list, dict)):
                detail = "{}={} items".format(check_key, len(v))
            else:
                detail = "{}={}".format(check_key, repr(v)[:60])
    elif ok:
        if isinstance(result, dict):
            detail = "keys={}".format(list(result.keys())[:5])
        elif isinstance(result, str):
            detail = result[:80]
    else:
        detail = str(result)[:150]
    RESULTS.append((group, tool, status, detail))
    print("[{}] {}/{}: {}".format(status, group, tool, detail), flush=True)
    return ok, result

print("=" * 65)
print("PHASE 6 - E2E TEST - 27 TOOLS ON REAL REVIT MODEL")
print("=" * 65)

# ── G1: Model Status & Info ───────────────────────────────────────
print("\n--- G1: Model Status & Info ---")
test("G1", "get_revit_status", check_key="status")
ok_mi, mi = test("G1", "get_revit_model_info", check_key="element_summary")
ok_ll, lv = test("G1", "list_levels", check_key="levels")

# ── G2: Views ────────────────────────────────────────────────────
print("\n--- G2: Views ---")
ok_rv, rv = test("G2", "list_revit_views", check_key="views_by_type")
test("G2", "get_current_view_info", check_key="name")
test("G2", "get_revit_view", {})

# ── G3: Families ─────────────────────────────────────────────────
print("\n--- G3: Families ---")
test("G3", "list_family_categories", check_key="categories")
test("G3", "list_families", {"category": "Doors"}, check_key="families")

# ── G4: Catalog & Volumes ────────────────────────────────────────
print("\n--- G4: Catalog & Volumes ---")
ok_cat, cat = test("G4", "bim_catalog",
    {"categories": ["Walls", "Floors", "Columns", "Doors", "Windows"]},
    check_key="Walls")
ok_vol, vol = test("G4", "bim_volumes", check_key="total_volume_m3")

# Extract element ID
elem_id = None
if ok_cat and isinstance(cat, dict) and "Walls" in cat:
    w = cat["Walls"]
    if isinstance(w, dict):
        for t in w.get("types", []):
            if isinstance(t, dict) and t.get("sample_ids"):
                elem_id = t["sample_ids"][0]
                break

# ── G5: Search & Inspect ─────────────────────────────────────────
print("\n--- G5: Search & Inspect ---")
test("G5", "bim_search", {"query": "кирпичные стены"}, check_key="elements")
test("G5", "bim_query", {"query": "монолитные перекрытия"}, check_key="query")
test("G5", "get_current_view_elements", {}, check_key="elements")
test("G5", "list_category_parameters", {"category": "Walls"}, check_key="parameters")
if elem_id:
    test("G5", "bim_inspect", {"element_id": elem_id}, check_key="element_id")
else:
    RESULTS.append(("G5","bim_inspect","SKIP","no elem_id"))
    print("[SKIP] G5/bim_inspect: no elem_id", flush=True)

# ── G6: Analytics ────────────────────────────────────────────────
print("\n--- G6: Analytics ---")
test("G6", "bim_summary", {"group_by": "category"}, check_key="summary")
test("G6", "bim_summary", {"group_by": "level"}, check_key="summary")
test("G6", "bim_audit", check_key="issues")
test("G6", "bim_report", check_key="report")

# ── G7: VOR / Tender ─────────────────────────────────────────────
print("\n--- G7: VOR / Tender ---")
test("G7", "bim_vor_generate", check_key="vor_items")
vor_sample = json.dumps([
    {"name": "Кирпичная кладка стен", "unit": "м2", "volume": 1500},
    {"name": "Монолитные перекрытия", "unit": "м3", "volume": 300},
    {"name": "Витражное остекление", "unit": "м2", "volume": 450},
])
test("G7", "vor_vs_bim", {"vor_data": vor_sample}, check_key="matches")

# ── G8: Linked Files ─────────────────────────────────────────────
print("\n--- G8: Linked Files ---")
ok_lf, lf = test("G8", "list_linked_files", check_key="links")
link_name = None
if ok_lf and isinstance(lf, dict) and "links" in lf:
    ll = lf["links"]
    if ll and isinstance(ll[0], dict):
        link_name = ll[0].get("name")
if link_name:
    test("G8", "bim_catalog_linked", {"link_name": link_name, "categories": ["Walls"]})
    print("  -> link: {}".format(link_name), flush=True)
else:
    RESULTS.append(("G8","bim_catalog_linked","SKIP","no loaded links"))
    print("[SKIP] G8/bim_catalog_linked: no loaded links", flush=True)

# ── G9: Export ───────────────────────────────────────────────────
print("\n--- G9: Export ---")
out = r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\phase6_export.xlsx"
test("G9", "bim_export_excel",
    {"output_path": out, "categories": ["Walls","Floors","Columns","Doors","Windows"]},
    check_key="path")

# ── G10: Code Execution & Coloring ───────────────────────────────
print("\n--- G10: Code Execution & Coloring ---")
code = (
    "import json\n"
    "walls = list(DB.FilteredElementCollector(doc)"
    ".OfCategory(DB.BuiltInCategory.OST_Walls)"
    ".WhereElementIsNotElementType())\n"
    "print(json.dumps({'wall_count':len(walls),'doc':doc.Title}))\n"
)
test("G10", "execute_revit_code", {"code": code}, check_key="status")
test("G10", "color_splash", {"query": "монолитные стены", "color": [0, 120, 255]}, check_key="colored_count")
test("G10", "clear_colors", {}, check_key="cleared_count")

# ── Summary ──────────────────────────────────────────────────────
print()
print("=" * 65)
print("SUMMARY")
print("=" * 65)
counts = {}
for g, t, s, d in RESULTS:
    counts[s] = counts.get(s, 0) + 1

print("Total: {} | PASS: {} | FAIL: {} | WARN: {} | SKIP: {}".format(
    len(RESULTS), counts.get("PASS",0), counts.get("FAIL",0),
    counts.get("WARN",0), counts.get("SKIP",0)))

for label in ("FAIL", "WARN"):
    items = [(g,t,d) for g,t,s,d in RESULTS if s == label]
    if items:
        print("\n{}S:".format(label))
        for g,t,d in items:
            print("  {}/{}: {}".format(g, t, d))

report = {
    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    "results": [{"group":g,"tool":t,"status":s,"detail":d} for g,t,s,d in RESULTS],
    "summary": counts
}
with open(r"C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\phase6_results.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("\nSaved: phase6_results.json")
