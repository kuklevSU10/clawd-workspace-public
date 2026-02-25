import json

with open(r"C:\Users\kuklev.d.s\clawd\tools\masonry_test_results.json", encoding="utf-8") as f:
    results = json.load(f)

print(f"Позиций в результатах: {len(results)}")
for r in results:
    if r.get("error"):
        print(f"\n--- ERROR: {r['error'][:50]} ---")
        continue
    print(f"\n--- {r.get('position_num','?')} | {r.get('position_name','?')[:50]} ---")
    print(f"  avr_match: {r.get('avr_match','')[:55]}")
    print(f"  confidence: {r.get('confidence','')}")
    print(f"  sub_rab: {len(r.get('sub_rab',[]))} | sub_mat: {len(r.get('sub_mat',[]))}")
    print(f"  price_check: {r.get('price_check','')}")
    print(f"  comment: {r.get('comment','')[:70]}")
