import json

with open(r"C:\Users\kuklev.d.s\clawd\tools\fill_vor_checkpoint.json", "r", encoding="utf-8") as f:
    cp = json.load(f)

# Add the rows processed in debug_crash.py
processed_in_debug = [142, 143, 144, 145, 147, 148, 149, 150, 152, 154, 156, 158, 159]
for r in processed_in_debug:
    if r not in cp["done_rows"]:
        cp["done_rows"].append(r)
cp["result_next_row"] = 998  # debug wrote to 812-997

with open(r"C:\Users\kuklev.d.s\clawd\tools\fill_vor_checkpoint.json", "w", encoding="utf-8") as f:
    json.dump(cp, f, ensure_ascii=False, indent=2)

done = len(cp["done_rows"])
nxt = cp["result_next_row"]
print(f"Checkpoint updated: {done} done rows, result_next_row={nxt}")
