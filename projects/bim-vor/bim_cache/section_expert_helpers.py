"""
Helpers for Section Expert agents.
Usage: from bim_cache.section_expert_helpers import load_registry, allocate_elements, check_allocated
"""
import json
import os

REGISTRY_PATH = r"C:\Users\kuklev.d.s\clawd\projects\bim-vor\results\element_allocations.json"


def load_registry():
    """Load the element allocation registry from disk."""
    if os.path.exists(REGISTRY_PATH):
        with open(REGISTRY_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {"version": "1.0", "allocations": {}, "by_section": {}}


def check_allocated(element_id):
    """Check if an element is already allocated. Returns allocation dict or None."""
    reg = load_registry()
    return reg["allocations"].get(str(element_id))


def allocate_elements(section_id, row_index, element_ids_with_meta):
    """
    Register elements for a section.
    
    Args:
        section_id: Section number (e.g. "33", "54")
        row_index: Row in the VOR Excel
        element_ids_with_meta: list of dicts [{id, type, vol_m3}, ...]
    
    Returns:
        dict with 'allocated' count and 'conflicts' list
    """
    reg = load_registry()
    conflicts = []
    new_allocations = []

    for elem in element_ids_with_meta:
        eid = str(elem["id"])
        if eid in reg["allocations"]:
            conflicts.append({"id": eid, "existing": reg["allocations"][eid]})
        else:
            reg["allocations"][eid] = {
                "section": str(section_id),
                "row": row_index,
                "type": elem.get("type", "?"),
                "vol_m3": elem.get("vol_m3", 0)
            }
            new_allocations.append(eid)

    sec_key = str(section_id)
    if sec_key not in reg["by_section"]:
        reg["by_section"][sec_key] = []
    reg["by_section"][sec_key].extend([int(e) for e in new_allocations])

    with open(REGISTRY_PATH, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)

    return {"allocated": len(new_allocations), "conflicts": conflicts}


def get_allocated_ids(section_id=None):
    """Get all allocated element IDs, optionally filtered by section."""
    reg = load_registry()
    if section_id:
        return reg["by_section"].get(str(section_id), [])
    return [int(k) for k in reg["allocations"].keys()]


def get_registry_summary():
    """Get a summary of the registry for logging/reporting."""
    reg = load_registry()
    summary = {
        "total_elements": len(reg["allocations"]),
        "sections": {}
    }
    for sec, ids in reg.get("by_section", {}).items():
        vols = []
        for eid in ids:
            alloc = reg["allocations"].get(str(eid), {})
            vols.append(alloc.get("vol_m3", 0))
        summary["sections"][sec] = {
            "count": len(ids),
            "total_vol_m3": round(sum(vols), 3)
        }
    return summary
