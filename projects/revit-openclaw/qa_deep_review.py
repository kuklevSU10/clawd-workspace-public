# qa_deep_review.py — Deep QA Review for revit-openclaw MCP tools
# Runs each of 18 tools, validates responses, outputs JSON results

import urllib.request, json, sys, os, time, traceback

MCP_URL = "http://localhost:8000/mcp"
RESULTS = []  # list of {tool, status, detail, data_quality}

def call(name, args=None):
    """Call MCP tool, return (is_error, parsed_response)"""
    if args is None:
        args = {}
    body = json.dumps({
        "jsonrpc": "2.0", "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": args}
    }).encode()
    req = urllib.request.Request(MCP_URL, data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.loads(r.read())
        text = d["result"]["content"][0]["text"]
        is_err = d["result"].get("isError", False)
        try:
            return is_err, json.loads(text)
        except Exception:
            return is_err, text

def record(tool, status, detail, data_quality=None):
    r = {"tool": tool, "status": status, "detail": detail}
    if data_quality:
        r["data_quality"] = data_quality
    RESULTS.append(r)
    mark = {"PASS": "[OK]", "FAIL": "[FAIL]", "WARN": "[WARN]", "PENDING_RELOAD": "[PEND]"}
    print(f"  {mark.get(status, '[??]')} {tool}: {detail}", flush=True)

# ============================================================
# 1. bim_catalog
# ============================================================
def test_bim_catalog():
    print("\n=== bim_catalog ===", flush=True)
    try:
        err, data = call("bim_catalog", {"categories": ["Walls"]})
        if err:
            record("bim_catalog", "FAIL", f"isError=True: {str(data)[:200]}")
            return
        if not isinstance(data, dict):
            record("bim_catalog", "FAIL", f"Expected dict, got {type(data).__name__}")
            return
        walls = data.get("Walls", {})
        types = walls.get("types", [])
        if not types:
            record("bim_catalog", "FAIL", "No types returned for Walls")
            return
        unknown_count = sum(1 for t in types if t.get("name", "") in ("Unknown", "", None))
        total = len(types)
        named = total - unknown_count
        pct = round(named / total * 100, 1) if total else 0
        quality = f"{named}/{total} named ({pct}%)"
        if unknown_count > total * 0.3:
            record("bim_catalog", "WARN", f"Too many Unknown types: {unknown_count}/{total}", quality)
        else:
            record("bim_catalog", "PASS", f"{total} wall types returned", quality)
    except Exception as e:
        record("bim_catalog", "FAIL", f"Exception: {e}")

# ============================================================
# 2. bim_inspect
# ============================================================
def test_bim_inspect():
    print("\n=== bim_inspect ===", flush=True)
    try:
        # First get a valid element ID from catalog
        err, cat = call("bim_catalog", {"categories": ["Walls"]})
        if err or not isinstance(cat, dict):
            record("bim_inspect", "FAIL", "Cannot get element IDs from catalog")
            return
        walls = cat.get("Walls", {})
        types = walls.get("types", [])
        if not types:
            record("bim_inspect", "FAIL", "No wall types to inspect")
            return
        # Get first instance ID
        first_type = types[0]
        instances = first_type.get("instances", [])
        if not instances:
            record("bim_inspect", "FAIL", f"No instances in type '{first_type.get('name')}'")
            return
        eid = instances[0] if isinstance(instances[0], (int, str)) else instances[0].get("id")
        err2, data2 = call("bim_inspect", {"element_id": int(eid)})
        if err2:
            record("bim_inspect", "FAIL", f"isError=True: {str(data2)[:200]}")
            return
        if not isinstance(data2, dict):
            record("bim_inspect", "FAIL", f"Expected dict, got {type(data2).__name__}")
            return
        # Check key fields
        has_params = "parameters" in data2 or "params" in data2 or "properties" in data2
        has_category = "category" in data2 or "Category" in data2
        detail = f"Keys: {list(data2.keys())[:8]}"
        if has_params or len(data2.keys()) > 3:
            record("bim_inspect", "PASS", detail)
        else:
            record("bim_inspect", "WARN", f"Sparse response: {detail}")
    except Exception as e:
        record("bim_inspect", "FAIL", f"Exception: {e}")

# ============================================================
# 3. bim_search
# ============================================================
def test_bim_search():
    print("\n=== bim_search ===", flush=True)
    try:
        err, data = call("bim_search", {"query": "wall"})
        if err:
            record("bim_search", "FAIL", f"isError=True: {str(data)[:200]}")
            return
        # data could be list or dict with results
        if isinstance(data, list):
            count = len(data)
        elif isinstance(data, dict):
            count = len(data.get("results", data.get("elements", [])))
        else:
            record("bim_search", "FAIL", f"Unexpected type: {type(data).__name__}")
            return
        if count > 0:
            record("bim_search", "PASS", f"{count} results for 'wall'")
        else:
            record("bim_search", "WARN", "0 results for 'wall'")
    except Exception as e:
        record("bim_search", "FAIL", f"Exception: {e}")

# ============================================================
# 4. bim_query
# ============================================================
def test_bim_query():
    print("\n=== bim_query ===", flush=True)
    try:
        err, data = call("bim_query", {
            "category": "Walls",
            "filters": [],
            "output_fields": ["id", "type_name", "level"]
        })
        if err:
            record("bim_query", "FAIL", f"isError=True: {str(data)[:200]}")
            return
        if isinstance(data, dict):
            elements = data.get("elements", data.get("results", []))
        elif isinstance(data, list):
            elements = data
        else:
            record("bim_query", "FAIL", f"Unexpected type: {type(data).__name__}")
            return
        if len(elements) > 0:
            record("bim_query", "PASS", f"{len(elements)} wall elements queried")
        else:
            record("bim_query", "WARN", "0 elements returned")
    except Exception as e:
        record("bim_query", "FAIL", f"Exception: {e}")

# ============================================================
# 5. bim_summary
# ============================================================
def test_bim_summary():
    print("\n=== bim_summary ===", flush=True)
    try:
        err, data = call("bim_summary")
        if err:
            record("bim_summary", "FAIL", f"isError=True: {str(data)[:200]}")
            return
        if not isinstance(data, dict):
            record("bim_summary", "FAIL", f"Expected dict, got {type(data).__name__}")
            return
        # Check for unrecognized elements
        categories = data.get("categories", data.get("summary", {}))
        total_el = 0
        unrecognized = 0
        if isinstance(categories, dict):
            for k, v in categories.items():
                cnt = v if isinstance(v, int) else v.get("count", 0)
                total_el += cnt
                if "_unrecognized" in k.lower() or "other" in k.lower():
                    unrecognized += cnt
        elif isinstance(categories, list):
            for item in categories:
                cnt = item.get("count", 0)
                total_el += cnt
                name = item.get("name", item.get("category", ""))
                if "_unrecognized" in name.lower() or "other" in name.lower():
                    unrecognized += cnt
        
        total_key = data.get("total_elements", data.get("total", total_el))
        pct_unrec = round(unrecognized / total_key * 100, 1) if total_key else 0
        quality = f"total={total_key}, unrecognized={unrecognized} ({pct_unrec}%)"
        if pct_unrec > 50:
            record("bim_summary", "WARN", f"High unrecognized: {quality}", quality)
        else:
            record("bim_summary", "PASS", f"Summary OK: {quality}", quality)
    except Exception as e:
        record("bim_summary", "FAIL", f"Exception: {e}")

# ============================================================
# 6. bim_volumes
# ============================================================
def test_bim_volumes():
    print("\n=== bim_volumes ===", flush=True)
    try:
        err, data = call("bim_volumes", {"categories": ["Walls"]})
        if err:
            record("bim_volumes", "FAIL", f"isError=True: {str(data)[:200]}")
            return
        if isinstance(data, dict):
            items = data.get("volumes", data.get("Walls", data.get("results", [])))
            if isinstance(items, dict):
                items = [items]
        elif isinstance(data, list):
            items = data
        else:
            record("bim_volumes", "FAIL", f"Unexpected type: {type(data).__name__}")
            return
        # Check that volumes are >0
        has_positive = False
        if isinstance(items, list):
            for it in items:
                if isinstance(it, dict):
                    for k, v in it.items():
                        if isinstance(v, (int, float)) and v > 0:
                            has_positive = True
                            break
        if has_positive:
            record("bim_volumes", "PASS", f"Volume data with positive values")
        else:
            record("bim_volumes", "WARN", f"No positive volume values found. Data: {str(data)[:300]}")
    except Exception as e:
        record("bim_volumes", "FAIL", f"Exception: {e}")

# ============================================================
# 7. bim_audit
# ============================================================
def test_bim_audit():
    print("\n=== bim_audit ===", flush=True)
    try:
        err, data = call("bim_audit")
        if err:
            record("bim_audit", "FAIL", f"isError=True: {str(data)[:200]}")
            return
        if isinstance(data, dict):
            record("bim_audit", "PASS", f"Audit returned: keys={list(data.keys())[:8]}")
        elif isinstance(data, str):
            record("bim_audit", "PASS", f"Audit returned text: {data[:200]}")
        else:
            record("bim_audit", "WARN", f"Unexpected type: {type(data).__name__}")
    except Exception as e:
        record("bim_audit", "FAIL", f"Exception: {e}")

# ============================================================
# 8. bim_report
# ============================================================
def test_bim_report():
    print("\n=== bim_report ===", flush=True)
    try:
        err, data = call("bim_report", {"categories": ["Walls", "Doors"]})
        if err:
            record("bim_report", "FAIL", f"isError=True: {str(data)[:200]}")
            return
        if isinstance(data, (dict, str)):
            record("bim_report", "PASS", f"Report generated, type={type(data).__name__}")
        else:
            record("bim_report", "WARN", f"Unexpected type: {type(data).__name__}")
    except Exception as e:
        record("bim_report", "FAIL", f"Exception: {e}")

# ============================================================
# 9. bim_vor_generate
# ============================================================
def test_bim_vor_generate():
    print("\n=== bim_vor_generate ===", flush=True)
    try:
        err, data = call("bim_vor_generate")
        if err:
            record("bim_vor_generate", "FAIL", f"isError=True: {str(data)[:200]}")
            return
        if isinstance(data, dict):
            positions = data.get("positions", data.get("items", []))
        elif isinstance(data, list):
            positions = data
        else:
            record("bim_vor_generate", "FAIL", f"Unexpected type: {type(data).__name__}")
            return
        if not positions:
            record("bim_vor_generate", "WARN", "No positions generated")
            return
        pos_with_vol = 0
        for p in positions:
            vol = p.get("volume", p.get("quantity", p.get("value", 0)))
            if isinstance(vol, (int, float)) and vol > 0:
                pos_with_vol += 1
        quality = f"{pos_with_vol}/{len(positions)} positions with volume>0"
        if pos_with_vol == 0:
            record("bim_vor_generate", "WARN", f"No positions with positive volumes", quality)
        else:
            record("bim_vor_generate", "PASS", f"{len(positions)} positions, {quality}", quality)
    except Exception as e:
        record("bim_vor_generate", "FAIL", f"Exception: {e}")

# ============================================================
# 10. vor_vs_bim
# ============================================================
def test_vor_vs_bim():
    print("\n=== vor_vs_bim ===", flush=True)
    try:
        vor_data = json.dumps([
            {"name": "Кирпичная кладка стен", "unit": "м2", "volume": 1500},
            {"name": "Монолитные перекрытия", "unit": "м3", "volume": 300},
            {"name": "Окна ПВХ", "unit": "шт", "volume": 50},
            {"name": "Двери внутренние", "unit": "шт", "volume": 100},
        ])
        err, data = call("vor_vs_bim", {"vor_json": vor_data})
        if err:
            record("vor_vs_bim", "FAIL", f"isError=True: {str(data)[:200]}")
            return
        if isinstance(data, dict):
            matches = data.get("matches", data.get("comparisons", data.get("results", [])))
        elif isinstance(data, list):
            matches = data
        else:
            record("vor_vs_bim", "FAIL", f"Unexpected type: {type(data).__name__}")
            return
        matched_count = 0
        if isinstance(matches, list):
            for m in matches:
                if m.get("matched", m.get("bim_volume", m.get("status", ""))) not in (None, "", "unmatched", False, 0):
                    matched_count += 1
        quality = f"{matched_count}/4 matched"
        record("vor_vs_bim", "PASS", f"Comparison done: {quality}", quality)
    except Exception as e:
        record("vor_vs_bim", "FAIL", f"Exception: {e}")

# ============================================================
# 11. bim_links
# ============================================================
def test_bim_links():
    print("\n=== bim_links ===", flush=True)
    try:
        err, data = call("bim_links")
        if err:
            # Might legitimately have no links
            if "no linked" in str(data).lower() or "empty" in str(data).lower():
                record("bim_links", "PASS", "No linked models (expected if none loaded)")
            else:
                record("bim_links", "FAIL", f"isError=True: {str(data)[:200]}")
            return
        record("bim_links", "PASS", f"Links returned: {str(data)[:200]}")
    except Exception as e:
        record("bim_links", "FAIL", f"Exception: {e}")

# ============================================================
# 12. list_linked_files
# ============================================================
def test_list_linked_files():
    print("\n=== list_linked_files ===", flush=True)
    try:
        err, data = call("list_linked_files")
        if err:
            if "no linked" in str(data).lower() or "empty" in str(data).lower() or "0 link" in str(data).lower():
                record("list_linked_files", "PASS", "No linked files (expected)")
            else:
                record("list_linked_files", "FAIL", f"isError=True: {str(data)[:200]}")
            return
        record("list_linked_files", "PASS", f"Linked files: {str(data)[:200]}")
    except Exception as e:
        record("list_linked_files", "FAIL", f"Exception: {e}")

# ============================================================
# 13. bim_catalog_linked
# ============================================================
def test_bim_catalog_linked():
    print("\n=== bim_catalog_linked ===", flush=True)
    try:
        err, data = call("bim_catalog_linked")
        if err:
            if "no linked" in str(data).lower() or "not loaded" in str(data).lower():
                record("bim_catalog_linked", "PASS", "No linked models to catalog (expected)")
            else:
                record("bim_catalog_linked", "FAIL", f"isError=True: {str(data)[:200]}")
            return
        record("bim_catalog_linked", "PASS", f"Linked catalog: {str(data)[:200]}")
    except Exception as e:
        record("bim_catalog_linked", "FAIL", f"Exception: {e}")

# ============================================================
# 14. bim_export_excel
# ============================================================
def test_bim_export_excel():
    print("\n=== bim_export_excel ===", flush=True)
    try:
        err, data = call("bim_export_excel", {"categories": ["Walls"]})
        if err:
            record("bim_export_excel", "FAIL", f"isError=True: {str(data)[:200]}")
            return
        # Check if file was created
        file_path = None
        if isinstance(data, dict):
            file_path = data.get("file_path", data.get("path", data.get("file", None)))
        elif isinstance(data, str):
            # Might be a path or message
            if ".xlsx" in data or ".xls" in data:
                file_path = data.strip()
        
        if file_path and os.path.exists(file_path):
            size = os.path.getsize(file_path)
            if size > 0:
                record("bim_export_excel", "PASS", f"File created: {file_path} ({size} bytes)")
            else:
                record("bim_export_excel", "FAIL", f"File is empty: {file_path}")
        else:
            record("bim_export_excel", "WARN", f"File not found. Response: {str(data)[:300]}")
    except Exception as e:
        record("bim_export_excel", "FAIL", f"Exception: {e}")

# ============================================================
# 15. execute_revit_code
# ============================================================
def test_execute_revit_code():
    print("\n=== execute_revit_code ===", flush=True)
    try:
        code = """
import clr
clr.AddReference('RevitAPI')
from Autodesk.Revit.DB import FilteredElementCollector, BuiltInCategory
collector = FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_Walls).WhereElementIsNotElementType()
count = collector.GetElementCount()
result = str(count)
"""
        err, data = call("execute_revit_code", {"code": code})
        if err:
            record("execute_revit_code", "FAIL", f"isError=True: {str(data)[:200]}")
            return
        # Parse wall count
        result_str = str(data)
        # Try to extract number
        import re
        numbers = re.findall(r'\d+', result_str)
        if numbers:
            wall_count = int(numbers[-1])
            if wall_count > 10000:
                record("execute_revit_code", "PASS", f"Wall count = {wall_count} (expected ~18992)")
            else:
                record("execute_revit_code", "WARN", f"Wall count = {wall_count} (expected ~18992)")
        else:
            record("execute_revit_code", "WARN", f"Could not parse wall count from: {result_str[:200]}")
    except Exception as e:
        record("execute_revit_code", "FAIL", f"Exception: {e}")

# ============================================================
# 16-18. PENDING_RELOAD tools
# ============================================================
def test_color_splash():
    print("\n=== color_splash (PENDING_RELOAD) ===", flush=True)
    try:
        err, data = call("color_splash", {"category_name": "Walls", "parameter_name": "Level"})
        if err:
            record("color_splash", "PENDING_RELOAD", f"Error (expected before reload): {str(data)[:200]}")
        else:
            record("color_splash", "PENDING_RELOAD", f"Returned (needs reload to verify fix): {str(data)[:200]}")
    except Exception as e:
        record("color_splash", "PENDING_RELOAD", f"Exception (needs reload): {e}")

def test_clear_colors():
    print("\n=== clear_colors (PENDING_RELOAD) ===", flush=True)
    try:
        err, data = call("clear_colors", {"category_name": "Walls"})
        if err:
            record("clear_colors", "PENDING_RELOAD", f"Error (expected before reload): {str(data)[:200]}")
        else:
            record("clear_colors", "PENDING_RELOAD", f"Returned (needs reload to verify fix): {str(data)[:200]}")
    except Exception as e:
        record("clear_colors", "PENDING_RELOAD", f"Exception (needs reload): {e}")

def test_list_category_parameters():
    print("\n=== list_category_parameters (PENDING_RELOAD) ===", flush=True)
    try:
        err, data = call("list_category_parameters", {"category_name": "Walls"})
        if err:
            record("list_category_parameters", "PENDING_RELOAD", f"Error (expected before reload): {str(data)[:200]}")
        else:
            record("list_category_parameters", "PENDING_RELOAD", f"Returned (needs reload to verify fix): {str(data)[:200]}")
    except Exception as e:
        record("list_category_parameters", "PENDING_RELOAD", f"Exception (needs reload): {e}")


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    print("=" * 60, flush=True)
    print("QA DEEP REVIEW - revit-openclaw MCP Tools", flush=True)
    print("=" * 60, flush=True)
    
    tests = [
        test_bim_catalog,
        test_bim_inspect,
        test_bim_search,
        test_bim_query,
        test_bim_summary,
        test_bim_volumes,
        test_bim_audit,
        test_bim_report,
        test_bim_vor_generate,
        test_vor_vs_bim,
        test_bim_links,
        test_list_linked_files,
        test_bim_catalog_linked,
        test_bim_export_excel,
        test_execute_revit_code,
        test_color_splash,
        test_clear_colors,
        test_list_category_parameters,
    ]
    
    for t in tests:
        try:
            t()
        except Exception as e:
            record(t.__name__.replace("test_", ""), "FAIL", f"Uncaught: {e}")
    
    # Summary
    print("\n" + "=" * 60, flush=True)
    print("SUMMARY", flush=True)
    print("=" * 60, flush=True)
    
    pass_count = sum(1 for r in RESULTS if r["status"] == "PASS")
    fail_count = sum(1 for r in RESULTS if r["status"] == "FAIL")
    warn_count = sum(1 for r in RESULTS if r["status"] == "WARN")
    pend_count = sum(1 for r in RESULTS if r["status"] == "PENDING_RELOAD")
    
    print(f"PASS: {pass_count}", flush=True)
    print(f"FAIL: {fail_count}", flush=True)
    print(f"WARN: {warn_count}", flush=True)
    print(f"PENDING_RELOAD: {pend_count}", flush=True)
    print(f"TOTAL: {len(RESULTS)}", flush=True)
    
    # Save results to JSON
    results_path = os.path.join(os.path.dirname(__file__), "qa_results.json")
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(RESULTS, f, ensure_ascii=False, indent=2)
    print(f"\nResults saved to: {results_path}", flush=True)
