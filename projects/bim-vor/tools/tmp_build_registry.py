"""Task 1: Build Element Allocation Registry from section_23_done.json and section_32_bim.json"""
import json, os

RESULTS = r"C:\Users\kuklev.d.s\clawd\projects\bim-vor\results"

# --- Read section 23 ---
with open(os.path.join(RESULTS, "section_23_done.json"), encoding="utf-8") as f:
    s23 = json.load(f)

# --- Read section 32 ---
with open(os.path.join(RESULTS, "section_32_bim.json"), encoding="utf-8") as f:
    s32 = json.load(f)

registry = {
    "version": "1.0",
    "description": "Element Allocation Registry - prevents double counting",
    "allocations": {},
    "by_section": {"23": [], "32": []}
}

# Section 23: floors from positions
for pos in s23.get("positions", []):
    if pos.get("status") == "not_in_bim":
        continue
    row = pos.get("row_index", 0)
    etype = pos.get("element_type", "OST_Floors")
    vol = pos.get("bim_volume", 0)
    eids = pos.get("element_ids", [])
    count = len(eids) if eids else 0
    vol_each = round(vol / count, 3) if count > 0 else 0

    for eid in eids:
        registry["allocations"][str(eid)] = {
            "section": "23",
            "row": row,
            "type": "OST_Floors",
            "vol_m3": vol_each
        }
        registry["by_section"]["23"].append(eid)

# Section 32: columns
for eid in s32.get("columns", {}).get("ids", []):
    col_count = s32["columns"]["count"]
    col_vol = s32["columns"]["total_vol"]
    vol_each = round(col_vol / col_count, 3) if col_count > 0 else 0
    registry["allocations"][str(eid)] = {
        "section": "32",
        "row": 112,
        "type": "OST_StructuralColumns",
        "vol_m3": vol_each
    }
    registry["by_section"]["32"].append(eid)

# Section 32: walls_250 (currently empty but include for completeness)
for eid in s32.get("walls_250", {}).get("ids", []):
    registry["allocations"][str(eid)] = {
        "section": "32",
        "row": 114,
        "type": "OST_Walls_250",
        "vol_m3": 0
    }
    registry["by_section"]["32"].append(eid)

# Section 32: walls_200
w200 = s32.get("walls_200", {})
w200_count = w200.get("count", 0)
w200_vol = w200.get("total_vol", 0)
vol_each_200 = round(w200_vol / w200_count, 3) if w200_count > 0 else 0
for eid in w200.get("ids", []):
    registry["allocations"][str(eid)] = {
        "section": "32",
        "row": 116,
        "type": "OST_Walls_200",
        "vol_m3": vol_each_200
    }
    registry["by_section"]["32"].append(eid)

# Save
out_path = os.path.join(RESULTS, "element_allocations.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(registry, f, ensure_ascii=False, indent=2)

# Summary
print("=== ELEMENT ALLOCATION REGISTRY ===", flush=True)
print(f"Total allocations: {len(registry['allocations'])}", flush=True)
for sec, ids in registry["by_section"].items():
    print(f"  Section {sec}: {len(ids)} elements", flush=True)
print(f"\nSaved to: {out_path}", flush=True)

# Breakdown by type
types = {}
for alloc in registry["allocations"].values():
    t = alloc["type"]
    types[t] = types.get(t, 0) + 1
print("\nBy type:", flush=True)
for t, c in sorted(types.items()):
    print(f"  {t}: {c}", flush=True)
