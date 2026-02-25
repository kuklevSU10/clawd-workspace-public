import json
with open(r"C:\Users\kuklev.d.s\clawd\tools\fill_vor_checkpoint.json", "r", encoding="utf-8") as f:
    cp = json.load(f)
done = len(cp["done_rows"])
total = 3209
pct = done/total*100
nxt = cp["result_next_row"]
print(f"Done: {done}/{total} ({pct:.1f}%), result_rows_written: {nxt}")
