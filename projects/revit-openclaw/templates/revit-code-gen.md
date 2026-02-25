# Revit Code Generation — Prompt Strategy for AI

## Overview

This document describes how an AI agent should use the two MCP servers
(**revit-mcp** and **revit-docs**) to answer user questions about a Revit model.

The workflow is: **Understand → Research → Generate → Execute → Verify**.

---

## 1. Tool Selection Guide

### revit-docs tools (documentation & knowledge)

| Tool | When to Use | Example |
|------|-------------|---------|
| `search_docs(query)` | **First step** — find relevant Revit API classes/methods | `search_docs("FilteredElementCollector")` |
| `retrieve_doc(slug)` | **Deep dive** — get full docs for a specific class from search results | `retrieve_doc("263cf06b-98be-...")` (slug from search_docs) |
| `retrieve_docs(slugs)` | **Batch retrieve** — get docs for multiple classes at once | `retrieve_docs(["slug1", "slug2"])` |
| `search_encyclopedias(query, section)` | **Construction domain knowledge** — not API, but building concepts | `search_encyclopedias("толщина кладки", "kladka")` |
| `search_library` | **Stub** — not implemented yet | — |
| `search_sdk` | **Stub** — not implemented yet | — |

### Decision tree

```
User question about Revit model
  │
  ├─ Need to know API class/method?
  │   └─ search_docs → retrieve_doc → generate code
  │
  ├─ Need construction domain knowledge?
  │   └─ search_encyclopedias → inform code generation
  │
  └─ Already know the API?
      └─ Generate code directly → execute
```

### When to use search_docs vs search_encyclopedias

- **search_docs**: "How do I get wall width?" → searches Revit API for `Wall`, `Width`, `Parameter`
- **search_encyclopedias**: "What is normal wall thickness for brick?" → searches construction knowledge

### Typical research flow

1. `search_docs("FilteredElementCollector")` → get slug
2. `retrieve_doc(slug)` → read constructor, methods, properties
3. `search_docs("BuiltInCategory")` → find category enum values
4. Optionally: `search_encyclopedias("стены кладка")` for domain context
5. Generate IronPython code based on documentation

---

## 2. IronPython Code Generation Rules

### Environment

- **IronPython 2.7** (NOT Python 3!)
- Runs inside Revit 2023 via pyRevit
- Pre-injected variables: `doc` (Document), `uidoc` (UIDocument), `DB` (Autodesk.Revit.DB)
- Output via `print()` — captured and returned in API response

### Syntax rules

```python
# YES — IronPython 2.7 compatible
print("Count: {}".format(count))
print("Name: " + str(name))

# NO — Python 3 only
# print(f"Count: {count}")  # f-strings not supported!
```

### Common patterns

#### Get all elements of a category
```python
collector = DB.FilteredElementCollector(doc)
walls = collector.OfCategory(DB.BuiltInCategory.OST_Walls) \
                 .WhereElementIsNotElementType() \
                 .ToElements()
print("Total walls: {}".format(len(list(walls))))
```

#### Get parameter value
```python
# By BuiltInParameter
param = element.get_Parameter(DB.BuiltInParameter.WALL_ATTR_WIDTH_PARAM)
if param:
    value = param.AsDouble()  # Internal units (feet)
    value_mm = value * 304.8  # Convert to mm
    print("Width: {} mm".format(value_mm))

# By name (string)
param = element.LookupParameter("Parameter Name")
if param:
    if param.StorageType == DB.StorageType.Double:
        value = param.AsDouble()
    elif param.StorageType == DB.StorageType.String:
        value = param.AsString()
    elif param.StorageType == DB.StorageType.Integer:
        value = param.AsInteger()
```

#### Get element type name
```python
wall = walls[0]
wall_type = doc.GetElement(wall.GetTypeId())
type_name = wall_type.get_Parameter(DB.BuiltInParameter.ALL_MODEL_TYPE_NAME).AsString()
# Or use: Element.Name.GetValue(wall_type)
```

#### Level-based filtering
```python
# Get level by name
levels = DB.FilteredElementCollector(doc) \
    .OfClass(DB.Level) \
    .ToElements()
target_level = None
for lv in levels:
    if Element.Name.GetValue(lv) == "01 Этаж +0,000":
        target_level = lv
        break

# Filter elements by level
if target_level:
    collector = DB.FilteredElementCollector(doc) \
        .OfCategory(DB.BuiltInCategory.OST_Floors) \
        .WhereElementIsNotElementType()
    floors_on_level = []
    for f in collector:
        level_param = f.get_Parameter(DB.BuiltInParameter.LEVEL_PARAM)
        if level_param and level_param.AsElementId() == target_level.Id:
            floors_on_level.append(f)
```

#### Unit conversion (Revit internal = feet)
```python
# Length: feet → mm
mm = feet_value * 304.8

# Area: sq.feet → sq.meters
sqm = sqft_value * 0.092903

# Volume: cubic feet → cubic meters
cbm = cuft_value * 0.0283168
```

#### Safe Name access (IronPython) — TESTED RULES
```python
# RULE: Different element types need different approaches!

# For Material objects: use .Name directly (Element.Name.GetValue FAILS!)
mat_name = mat.Name  # WORKS for Material

# For Level objects: .Name works directly
level_name = level.Name  # WORKS for Level

# For WallType / FamilySymbol: use parameter
type_name = wall_type.get_Parameter(DB.BuiltInParameter.ALL_MODEL_TYPE_NAME).AsString()

# For generic elements: try .Name first
try:
    name = element.Name
except:
    name = element.get_Parameter(DB.BuiltInParameter.ALL_MODEL_TYPE_NAME).AsString()
```

#### Wall width — use instance property, NOT parameter
```python
# CORRECT: Wall.Width property on instance
width_mm = wall.Width * 304.8

# WRONG: WALL_ATTR_WIDTH_PARAM is on the TYPE, not the instance!
# wall.get_Parameter(DB.BuiltInParameter.WALL_ATTR_WIDTH_PARAM)  # Returns None!
```

### Anti-patterns to AVOID

```python
# BAD: Using .Name directly (may throw AttributeError)
name = wall_type.Name

# BAD: f-strings (Python 3 only)
print(f"Result: {value}")

# BAD: Dictionary comprehensions with complex logic (IronPython issues)
# Keep it simple with for-loops

# BAD: Forgetting unit conversion
area = param.AsDouble()  # This is in sq.feet, not sq.meters!

# BAD: Not checking for None
value = element.get_Parameter(DB.BuiltInParameter.X).AsDouble()  # Crashes if param is None
```

---

## 3. Error Handling Strategy (3 attempts with correction)

### Attempt flow

```
Attempt 1: Generate and execute code
  │
  ├─ Success → Return result
  │
  └─ Error → Analyze error message + hints
      │
      Attempt 2: Fix based on error type
        │
        ├─ Success → Return result
        │
        └─ Error → Deeper analysis
            │
            Attempt 3: Research docs + rewrite
              │
              ├─ Success → Return result
              │
              └─ Error → Report failure with diagnostics
```

### Common errors and fixes

| Error Type | Typical Cause | Fix Strategy |
|-----------|---------------|-------------|
| `AttributeError: 'Name'` | IronPython can't access .Name | Use `Element.Name.GetValue(el)` |
| `NullReferenceException` | Element or parameter is None | Add null checks: `if param:` |
| `InvalidOperationException` | Missing transaction | Wrap in `DB.Transaction(doc, 'desc')` |
| `ArgumentException` | Wrong enum/category value | Look up correct `BuiltInCategory` or `BuiltInParameter` |
| Encoding errors | Cyrillic in output | Use `.encode('utf-8')` or `str()` wrapper |
| Empty output | print() not called / wrong variable | Add debug prints, check variable names |

### Correction prompts

**After Attempt 1 fails:**
```
The code failed with error: {error_type}: {error_message}
Hints from Revit: {hints}
Partial output (if any): {partial_output}

Fix the code. Common issues:
- Use Element.Name.GetValue(el) instead of el.Name
- Check for None before accessing .AsDouble() / .AsString()
- Internal units are feet, convert with * 304.8 (mm) or * 0.092903 (sqm)
```

**After Attempt 2 fails:**
```
Second attempt also failed: {error}
Let me search documentation for the correct approach.
[search_docs for the failing API]
[retrieve_doc for detailed usage]
Rewrite the code from scratch using the documentation.
```

---

## 4. Example Prompts (end-to-end)

### Example 1: "How many walls are thicker than 200mm?"

**Step 1 — Research:**
```
search_docs("Wall Width Parameter")
→ Find BuiltInParameter.WALL_ATTR_WIDTH_PARAM
```

**Step 2 — Generate IronPython:**
```python
collector = DB.FilteredElementCollector(doc)
walls = collector.OfCategory(DB.BuiltInCategory.OST_Walls) \
                 .WhereElementIsNotElementType() \
                 .ToElements()
count = 0
for wall in walls:
    width_param = wall.get_Parameter(DB.BuiltInParameter.WALL_ATTR_WIDTH_PARAM)
    if width_param:
        width_mm = width_param.AsDouble() * 304.8
        if width_mm > 200:
            count += 1
print("Walls thicker than 200mm: {}".format(count))
```

**Step 3 — Execute:**
```
POST http://localhost:48884/revit_mcp/execute_code/
{"code": "<code above>"}
```

### Example 2: "List unique materials in walls"

**Step 1 — Research:**
```
search_docs("CompoundStructure")
retrieve_doc(<slug>) → learn GetLayers(), MaterialId
search_docs("Material")
```

**Step 2 — Generate IronPython:**
```python
collector = DB.FilteredElementCollector(doc)
walls = collector.OfCategory(DB.BuiltInCategory.OST_Walls) \
                 .WhereElementIsNotElementType() \
                 .ToElements()
materials = set()
for wall in walls:
    wall_type = doc.GetElement(wall.GetTypeId())
    if wall_type:
        cs = wall_type.GetCompoundStructure()
        if cs:
            for i in range(cs.LayerCount):
                mat_id = cs.GetMaterialId(i)
                if mat_id != DB.ElementId.InvalidElementId:
                    mat = doc.GetElement(mat_id)
                    if mat:
                        materials.add(Element.Name.GetValue(mat))
for m in sorted(materials):
    print(m)
```

### Example 3: Complex query with level filtering

**Query:** "Count doors by type on each floor"

**Step 1 — Research:**
```
search_docs("Door BuiltInCategory")
search_docs("LEVEL_PARAM BuiltInParameter")
```

**Step 2 — Generate with grouping:**
```python
from collections import defaultdict  # Available in IronPython

doors = DB.FilteredElementCollector(doc) \
    .OfCategory(DB.BuiltInCategory.OST_Doors) \
    .WhereElementIsNotElementType() \
    .ToElements()

# Group: level_name -> type_name -> count
data = {}
for door in doors:
    level_param = door.get_Parameter(DB.BuiltInParameter.LEVEL_PARAM)  # or FAMILY_LEVEL_PARAM
    level_name = "Unknown"
    if level_param:
        level_el = doc.GetElement(level_param.AsElementId())
        if level_el:
            level_name = Element.Name.GetValue(level_el)
    
    door_type = doc.GetElement(door.GetTypeId())
    type_name = "Unknown"
    if door_type:
        type_name = Element.Name.GetValue(door_type)
    
    if level_name not in data:
        data[level_name] = {}
    if type_name not in data[level_name]:
        data[level_name][type_name] = 0
    data[level_name][type_name] += 1

for level in sorted(data.keys()):
    print("--- {} ---".format(level))
    for tname in sorted(data[level].keys()):
        print("  {}: {}".format(tname, data[level][tname]))
```

---

## 5. HTTP API Contract

### Execute code endpoint
```
POST http://localhost:48884/revit_mcp/execute_code/
Content-Type: application/json

{
    "code": "print('hello')",
    "description": "Test execution"
}
```

### Response (success)
```json
{
    "status": "success",
    "output": "hello\n",
    "description": "Test execution",
    "code_executed": "print('hello')"
}
```

### Response (error)
```json
{
    "status": "error",
    "error": "AttributeError: ...",
    "error_type": "AttributeError",
    "traceback": "...",
    "hints": ["Use Element.Name.GetValue(el) instead..."],
    "partial_output": "some output before crash"
}
```

---

## 6. Best Practices Summary

1. **Always research first** — search_docs before writing code
2. **IronPython 2.7** — no f-strings, no walrus operator, no type hints
3. **Null-safe** — always check `if param:` before `.AsDouble()`/`.AsString()`
4. **Unit conversion** — Revit uses imperial internally (feet, sq.feet, cu.feet)
5. **Name access** — use `Element.Name.GetValue(el)` not `el.Name`
6. **3 attempts max** — fix from error → fix from docs → report failure
7. **Print results** — code output is captured only via `print()`
8. **Keep code simple** — avoid complex list comprehensions, use explicit loops
9. **fromstring imports** — `from collections import defaultdict` works in IronPython
10. **No transactions needed** for read-only queries (only for model modifications)
