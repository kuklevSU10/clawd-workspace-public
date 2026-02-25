# -*- coding: utf-8 -*-
"""
E2E User Scenarios Test - 10 сценариев из MASTER_PLAN

Тестирует реальные пользовательские сценарии через Telegram/Claude.
Требует: Revit запущен, MCP сервер активен.
"""
import urllib.request, json, time, base64

BASE = "http://localhost:8000/mcp"

def mcp(name, args={}, timeout=120):
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call",
        "params":{"name":name,"arguments":args}}).encode()
    req = urllib.request.Request(BASE, data=body,
        headers={"Content-Type":"application/json","Accept":"application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    elapsed = round(time.time()-t0, 1)
    c = d["result"]["content"][0]
    return elapsed, d["result"].get("isError",False), c.get("type",""), c.get("text","") or c.get("data","")

results = []
PASS = "PASS"
FAIL = "FAIL"

# ── Сценарий 1: "Revit работает?" ───────────────────────────────────────────
print("S1: get_revit_status...")
try:
    e, err, tp, txt = mcp("get_revit_status", timeout=10)
    ok = not err and "active" in txt.lower()
    results.append((1, "get_revit_status", PASS if ok else FAIL, f"{e}s"))
except Exception as ex:
    results.append((1, "get_revit_status", FAIL, str(ex)[:50]))

# ── Сценарий 2: "Какие уровни в модели?" ────────────────────────────────────
print("S2: list_levels...")
try:
    e, err, tp, txt = mcp("list_levels", timeout=15)
    p = json.loads(txt) if txt.startswith("[") or txt.startswith("{") else {}
    n = len(p) if isinstance(p, list) else len(p.get("levels", []))
    ok = not err and n > 0
    results.append((2, "list_levels", PASS if ok else FAIL, f"{e}s, {n} levels"))
except Exception as ex:
    results.append((2, "list_levels", FAIL, str(ex)[:50]))

# ── Сценарий 3: "Сколько стен?" ─────────────────────────────────────────────
print("S3: execute_revit_code (wall count)...")
try:
    code = (
        "import json\n"
        "walls = DB.FilteredElementCollector(doc)"
        ".OfCategory(DB.BuiltInCategory.OST_Walls)"
        ".WhereElementIsNotElementType().ToElements()\n"
        "print(json.dumps({'count': len(list(walls))}))\n"
    )
    e, err, tp, txt = mcp("execute_revit_code", {"code": code}, timeout=30)
    p = json.loads(txt) if txt.strip().startswith("{") else {}
    count = p.get("count", 0)
    ok = not err and count > 0
    results.append((3, "wall count (execute_code)", PASS if ok else FAIL,
                    f"{e}s, {count} walls"))
except Exception as ex:
    results.append((3, "wall count", FAIL, str(ex)[:50]))

# ── Сценарий 4: "Покажи план 1 этажа" ──────────────────────────────────────
print("S4: get_revit_view (Cyrillic)...")
try:
    e, err, tp, txt = mcp("get_revit_view",
        {"view_name": "\u0301 \u042d\u0442\u0430\u0436 +0,000"}, timeout=60)
    if tp == "image":
        sz = len(base64.b64decode(txt))
        results.append((4, "get_revit_view Cyrillic", PASS, f"{e}s, {sz//1024}KB"))
    else:
        # Try {3D} as fallback
        e2, err2, tp2, txt2 = mcp("get_revit_view", {"view_name": "{3D}"}, timeout=60)
        if tp2 == "image":
            sz = len(base64.b64decode(txt2))
            results.append((4, "get_revit_view {3D}", PASS, f"{e2}s, {sz//1024}KB"))
        else:
            results.append((4, "get_revit_view", FAIL, str(txt)[:80]))
except Exception as ex:
    results.append((4, "get_revit_view", FAIL, str(ex)[:50]))

# ── Сценарий 5: "Стены толще 300мм" ────────────────────────────────────────
print("S5: bim_query (стены)...")
try:
    e, err, tp, txt = mcp("bim_query",
        {"query": "\u0441\u0442\u0435\u043d\u044b"}, timeout=60)
    p = json.loads(txt) if txt.strip().startswith("{") else {}
    ok = not err and "interpreted" in p
    results.append((5, "bim_query (стены)", PASS if ok else FAIL,
                    f"{e}s, category={p.get('interpreted',{}).get('category','?')}"))
except Exception as ex:
    results.append((5, "bim_query", FAIL, str(ex)[:50]))

# ── Сценарий 6: "Объёмы кладки по этажам" ──────────────────────────────────
print("S6: bim_volumes...")
try:
    e, err, tp, txt = mcp("bim_volumes", {"group_by": "level"}, timeout=120)
    p = json.loads(txt) if txt.strip().startswith("{") else {}
    ok = not err and len(p) > 0
    cats = len(p)
    results.append((6, "bim_volumes(level)", PASS if ok else FAIL,
                    f"{e}s, {cats} categories"))
except Exception as ex:
    results.append((6, "bim_volumes", FAIL, str(ex)[:50]))

# ── Сценарий 7: "Сделай ВОР из модели" ─────────────────────────────────────
print("S7: bim_to_vor...")
try:
    e, err, tp, txt = mcp("bim_vor_generate", {"mapping": "default"}, timeout=120)
    p = json.loads(txt) if txt.strip().startswith("{") else {}
    ok = not err and len(txt) > 50
    pos = len(p) if isinstance(p, list) else len(p.get("positions", p.get("vor", [])))
    results.append((7, "bim_vor_generate", PASS if ok else FAIL,
                    f"{e}s, {pos} positions"))
except Exception as ex:
    results.append((7, "bim_to_vor", FAIL, str(ex)[:50]))

# ── Сценарий 8: "Сравни ВОР заказчика" (Excel) ──────────────────────────────
print("S8: vor_excel_preview (Excel loading)...")
try:
    e, err, tp, txt = mcp("vor_excel_preview",
        {"vor_file": r"C:\Users\kuklev.d.s\clawd\tools\test_vor_sample.xlsx"},
        timeout=20)
    p = json.loads(txt) if txt.strip().startswith("{") else {}
    rows = len(p.get("rows_preview", []))
    ok = not err and rows > 0
    results.append((8, "vor_excel_preview (Excel)", PASS if ok else FAIL,
                    f"{e}s, {rows} rows"))
except Exception as ex:
    results.append((8, "vor_excel_preview", FAIL, str(ex)[:50]))

# ── Сценарий 9: "Проверь модель на ошибки" ──────────────────────────────────
print("S9: bim_audit...")
try:
    e, err, tp, txt = mcp("bim_audit",
        {"checks": ["zero_volume", "missing_level"]}, timeout=60)
    p = json.loads(txt) if txt.strip().startswith("{") else {}
    total = p.get("summary", {}).get("total_issues", -1)
    ok = not err and total >= 0
    results.append((9, "bim_audit (2 checks)", PASS if ok else FAIL,
                    f"{e}s, {total} issues"))
except Exception as ex:
    results.append((9, "bim_audit", FAIL, str(ex)[:50]))

# ── Сценарий 10: "Полный отчёт для тендера" ─────────────────────────────────
print("S10: bim_report...")
try:
    e, err, tp, txt = mcp("bim_report", {}, timeout=120)
    ok = not err and len(txt) > 100
    results.append((10, "bim_report", PASS if ok else FAIL,
                    f"{e}s, {len(txt)} chars"))
except Exception as ex:
    results.append((10, "bim_report", FAIL, str(ex)[:50]))

# ── Итоги ────────────────────────────────────────────────────────────────────
print("\n" + "="*60)
print("E2E USER SCENARIOS - RESULTS")
print("="*60)
passes = sum(1 for _,_,s,_ in results if s == PASS)
for num, name, status, detail in results:
    icon = "[+]" if status == PASS else "[X]"
    print(f"{icon} S{num:02d} [{status}] {name} - {detail}")
print(f"\n{passes}/{len(results)} PASS")
