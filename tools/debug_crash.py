"""Debug crash by running process_position for rows 100-110 in good list"""
import json, sys, traceback, os

# Add parent for imports
sys.path.insert(0, r"C:\Users\kuklev.d.s\clawd\tools")

# Mimic what fill_training_vor.py does
import fill_training_vor as fvr

fvr.init_log()

# Load data
with open(fvr.MATCHING, encoding="utf-8") as f:
    matching = json.load(f)

good = [x for x in matching if x.get("best_score", 0) >= fvr.MIN_SCORE and x.get("vor_unit", "")]
print(f"Good positions: {len(good)}")

# Load checkpoint
cp = fvr.load_checkpoint()
done_set = set(cp["done_rows"])
print(f"Done rows: {len(done_set)}, result_next_row={cp['result_next_row']}")

# Init DB
fvr.init_db()

stats = {"priced": 0, "low_score": 0, "no_match": 0, "no_sub_rows": 0, "errors": 0, "db_updated": 0}

# Try positions 99-110 in good list
for i, item in enumerate(good):
    if i < 99 or i > 112:
        continue
    vor_row = item["vor_row"]
    skip = "SKIP" if vor_row in done_set else ""
    print(f"\nProcessing good[{i}], vor_row={vor_row} num={item['vor_num']} {skip}")
    if vor_row in done_set:
        continue
    try:
        fvr.process_position(item, cp, stats)
        print(f"  OK - _vor_pending={len(fvr._vor_pending)}, _result_pending={len(fvr._result_pending)}")
    except Exception as e:
        print(f"  EXCEPTION: {type(e).__name__}: {e}")
        traceback.print_exc()
    except BaseException as e:
        print(f"  BASEEXCEPTION: {type(e).__name__}: {e}")
        traceback.print_exc()
        
print("\nDone. Testing flush_vor_updates...")
try:
    token = fvr.get_token()
    fvr.flush_vor_updates(token)
    fvr.flush_result_rows(token, cp)
    print("Flush OK")
except Exception as e:
    print(f"Flush EXCEPTION: {type(e).__name__}: {e}")
    traceback.print_exc()
