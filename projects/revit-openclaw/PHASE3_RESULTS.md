# Phase 3 Results — Integration of Two MCP Servers + Testing

**Date:** 2026-02-23  
**Model:** ФХ_ADMK_S1.1-1.3  
**Revit:** 2023, pyRevit Routes on localhost:48884  

---

## 1. Deliverables

### ✅ Prompt Strategy
- Created: `projects/revit-openclaw/templates/revit-code-gen.md`
- Contains: tool selection guide, IronPython code patterns, error handling strategy (3 attempts), example prompts, HTTP API contract

### ✅ 5 Scenarios Tested
All 5 scenarios executed successfully via `POST /execute_code/`.

---

## 2. Scenario Results

### Scenario 1: "Сколько стен толще 200мм?"
- **Status:** ✅ SUCCESS (2nd attempt — 1st failed because `WALL_ATTR_WIDTH_PARAM` is on type, not instance)
- **Latency:** 0.21s
- **Result:** 38 walls thicker than 200mm (all are 250mm)
- **Total walls:** 18,992
- **Width distribution:**
  - 1mm: 51, 5mm: 8669, 20mm: 1837, 25mm: 443, 50mm: 14
  - 80mm: 3919, 100mm: 633, 120mm: 633, 150mm: 72
  - 190mm: 2139, 200mm: 528, 250mm: 38
- **Key learning:** Use `wall.Width` property directly instead of `wall.get_Parameter(WALL_ATTR_WIDTH_PARAM)`. The parameter exists on the wall **type**, not the wall **instance**.

### Scenario 2: "Площадь всех перекрытий на 01 Этаж +0,000"
- **Status:** ✅ SUCCESS
- **Latency:** 0.12s (level lookup) + 0.13s (floor area) = 0.25s total
- **Result:** 21 floors, total area = **516.43 m²**
- **Level ID:** 274334 (elevation = 0.000m)
- **Key learning:** `LEVEL_PARAM` on floor instance works correctly, `HOST_AREA_COMPUTED` gives area in sq.feet (multiply by 0.092903 for m²).

### Scenario 3: "Список уникальных материалов стен"
- **Status:** ✅ SUCCESS (2nd attempt — 1st failed because `Element.Name.GetValue(mat)` doesn't work for Material objects)
- **Latency:** 0.17s
- **Result:** **77 unique materials** across 264 wall types with CompoundStructure (270 total)
- **Material categories found:** concrete (B30), bricks (керамический, силикатный), insulation (XPS, Knauf), gypsum boards (ГСП), waterproofing membranes, plaster, paint, sealants
- **Key learning:** For Material objects, use `mat.Name` directly (works fine). `Element.Name.GetValue(mat)` throws an exception. The `ALL_MODEL_TYPE_NAME` parameter also returns None for materials.

### Scenario 4: "Объём бетонных блоков (ББ) в модели"
- **Status:** ✅ SUCCESS
- **Latency:** 1.09s (iterates 18,992 walls)
- **Result:** **6,059 ББ walls**, total volume = **2,598.89 m³**
- **Top types by volume:**
  - Вн_ББ_D1450-F50-М100_190мм_EI 90: 411 pcs, 1,103.84 m³
  - Вн_ББ_D1450-F50-М100_190мм_EI 60: 914 pcs, 573.53 m³
  - Вн_ББ_D1450-F50-М100_190мм_EI 30: 66 pcs, 130.69 m³
  - Нр_ББ_D1450-F50-М100_190мм_E 60: 200 pcs, 119.96 m³
  - Вн_ББ_D1500-F50-М100_80мм_Перегородка: 3,487 pcs, 114.42 m³
- **Key learning:** Filtering by Cyrillic "ББ" in type name works via `ord()` character comparison (ord('Б') = 1041). `HOST_VOLUME_COMPUTED` gives volume in cubic feet (× 0.0283168 for m³).

### Scenario 5: "Количество дверей по типам на каждом этаже"
- **Status:** ✅ SUCCESS
- **Latency:** 0.26s
- **Result:** **3,229 doors**, **125 unique door types**, **43 levels with doors**
- **All doors have level assignments** (0 without level)
- **Sample (level 02 Этаж +7,500):** 136 doors, including ДМ (metal doors), ДПМ (fire doors), ДО (opening doors), ЛД (access doors)
- **Key learning:** `FAMILY_LEVEL_PARAM` works for doors. Type name via `ALL_MODEL_TYPE_NAME` parameter on the door type element.

---

## 3. revit-docs MCP Server Test

| Tool | Query | Latency | Results |
|------|-------|---------|---------|
| `search_docs` | "FilteredElementCollector" | 0.00s (cached) / ~1.5s (first call) | 10 results |
| `retrieve_doc` | slug for FilteredElementCollector | 0.00s (cached) / ~2s (first call) | Full class docs |
| `search_encyclopedias` | "бетонные блоки стены" | 0.00s (cached) | 3 results from kladka |

All 3 documentation tools operational. Cache (SQLite) works correctly — repeated queries are instant.

---

## 4. Problems Found

### P1: `WALL_ATTR_WIDTH_PARAM` is on Type, not Instance
- **Impact:** First attempt at Scenario 1 returned 0 results
- **Fix:** Use `wall.Width` property directly (available on wall instance)
- **Recommendation:** Document this in prompt strategy ✅ (done)

### P2: `Element.Name.GetValue()` fails for Material objects
- **Impact:** First attempt at Scenario 3 returned 0 materials (exception caught by `except: pass`)
- **Fix:** Use `mat.Name` directly for Material objects
- **Recommendation:** The `Element.Name.GetValue()` pattern should NOT be used universally. Rule: try `element.Name` first, fall back to `Element.Name.GetValue()` only if needed.

### P3: Cyrillic encoding in Windows console
- **Impact:** Terminal output is garbled (Windows codepage vs UTF-8)
- **Fix:** Write output to files with explicit `encoding='utf-8'` for proper reading
- **No impact on actual data** — Revit returns correct Unicode strings

### P4: No error body reading on HTTP 500
- **Impact:** When code execution fails, `urllib` raises HTTPError without reading the response body (which contains error details + hints)
- **Fix:** Catch HTTPError and read `e.read()` for error details
- **Recommendation:** Build a robust `execute()` helper that always returns the JSON body

### P5: Silent failures with `except: pass`
- **Impact:** Scenario 3 first attempt silently swallowed Material name errors
- **Recommendation:** Never use bare `except: pass` in production code. At minimum, log the error type.

---

## 5. Latency Summary

| Operation | Latency | Notes |
|-----------|---------|-------|
| `/status/` | ~0.05s | Health check |
| `/execute_code/` (simple) | 0.07-0.17s | Small collector queries |
| `/execute_code/` (18K walls) | 0.21-1.09s | Full model iteration |
| `search_docs` (cached) | <0.01s | SQLite cache |
| `search_docs` (first call) | 1-2s | HTTP to rvtdocs.com + revitapidocs.com |
| `retrieve_doc` (cached) | <0.01s | SQLite cache |
| `search_encyclopedias` | <0.01s | FTS5 local search |

**Observation:** Code execution is fast (sub-second for most queries). The bottleneck for complex queries is iterating large collections (18K walls → ~1s). Documentation retrieval is near-instant after first cache.

---

## 6. Recommendations for Phase 4

### R1: Build a robust Python client library
Create `revit_client.py` with:
- `execute(code, retries=3)` — auto-retry with error correction
- Proper error body parsing on HTTP 500
- Timing/logging built in
- Template system for common IronPython patterns

### R2: Pre-cache common documentation
On startup, pre-fetch docs for commonly used classes:
- FilteredElementCollector, Wall, Floor, Door, Window
- Level, Material, Parameter, BuiltInParameter, BuiltInCategory
- CompoundStructure, ElementId, Transaction

### R3: IronPython code templates
Create reusable templates for common operations:
- `count_by_category(category)` — count elements
- `group_by_level_and_type(category)` — pivot table
- `get_parameter_values(category, parameter)` — parameter extraction
- `filter_by_type_name(category, pattern)` — name-based filtering

### R4: Name access standardization
Establish clear rule for element name retrieval:
1. **Material:** `mat.Name` ✅
2. **Level:** `level.Name` ✅ (or `Element.Name.GetValue(level)`)
3. **WallType:** `type.get_Parameter(ALL_MODEL_TYPE_NAME).AsString()` ✅
4. **Generic:** Try `element.Name` first, fallback to parameter

### R5: Unit conversion constants
Define once, use everywhere:
```python
FT_TO_MM = 304.8
SQFT_TO_SQM = 0.092903
CUFT_TO_CUM = 0.0283168
```

### R6: Streaming for large results
For queries returning >1000 items, consider:
- Server-side aggregation (aggregate in IronPython, not on client)
- Pagination in the code itself
- Summary + detail format (print summary first, then optionally details)

---

## 7. Architecture Validated

```
User Question
    │
    ▼
┌─────────────────┐     ┌──────────────────┐
│  revit-docs MCP │     │   revit-mcp       │
│  (6 tools)      │     │   (14 tools)      │
│                 │     │                   │
│  search_docs    │     │  execute_code     │
│  retrieve_doc   │────▶│  (IronPython)     │
│  encyclopedias  │     │                   │
└─────────────────┘     └───────┬───────────┘
                                │
                                ▼
                        ┌───────────────┐
                        │  Revit 2023   │
                        │  pyRevit      │
                        │  localhost:   │
                        │  48884        │
                        └───────────────┘
```

**Flow proven:**
1. AI searches docs → understands API
2. AI generates IronPython code
3. Code executes in Revit context
4. Results returned as text output
5. If error → analyze hints → fix → retry (up to 3 times)

**All 5 scenarios completed successfully.** The two-server architecture works as designed.
