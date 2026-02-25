"""Task 3: Mark row_114 as NOT_IN_MODEL since no 250mm walls found anywhere."""
import json, os, sys

# Update section_32_bim.json with diagnostic note
RESULTS = r"C:\Users\kuklev.d.s\clawd\projects\bim-vor\results"

with open(os.path.join(RESULTS, "section_32_bim.json"), encoding="utf-8") as f:
    s32 = json.load(f)

s32["walls_250"]["note"] = "NOT_IN_MODEL - no 250mm walls found in host or linked files (diagnostic 2025-02-25)"
s32["walls_250"]["diagnostic_result"] = "checked host + 2 linked files, 0 walls 230-270mm found"

with open(os.path.join(RESULTS, "section_32_bim.json"), "w", encoding="utf-8") as f:
    json.dump(s32, f, ensure_ascii=False, indent=2)
print("Updated section_32_bim.json with NOT_IN_MODEL note", flush=True)

# Now write to Excel using openpyxl
try:
    from openpyxl import load_workbook
    
    xlsx_path = r"C:\Users\kuklev.d.s\clawd\projects\bim-vor\TEST_VOR.xlsx"
    wb = load_workbook(xlsx_path)
    ws = wb.active
    
    # Check current state of row 114
    current_e114 = ws.cell(row=114, column=5).value
    current_f114 = ws.cell(row=114, column=6).value
    print(f"Row 114 current state: E114={current_e114}, F114={current_f114}", flush=True)
    
    # Set volume to 0 (confirm it's 0)
    ws.cell(row=114, column=5).value = 0
    
    # Only write note to col 6 if it's empty
    if current_f114 is None or str(current_f114).strip() == "":
        ws.cell(row=114, column=6).value = "NOT_IN_MODEL - no 250mm walls in BIM, requires verification"
        print("Wrote NOT_IN_MODEL note to F114", flush=True)
    else:
        print(f"F114 already has data: '{current_f114}' - skipping overwrite", flush=True)
    
    wb.save(xlsx_path)
    print(f"Saved Excel: {xlsx_path}", flush=True)
    
except Exception as e:
    print(f"Excel error: {e}", flush=True)
    print("Will skip Excel update - note is in section_32_bim.json", flush=True)
