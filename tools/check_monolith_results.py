import json

with open(r"C:\Users\kuklev.d.s\clawd\tools\monolith_test_results.json", encoding="utf-8") as f:
    results = json.load(f)

print(f"Позиций в результатах: {len(results)}")
for r in results:
    print(f"\n--- {r.get('position_num','?')} | {r.get('position_name','?')[:50]} ---")
    print(f"  avr_match: {r.get('avr_match','')[:60]}")
    print(f"  confidence: {r.get('confidence','')}")
    print(f"  sub_rab: {len(r.get('sub_rab',[]))} строк")
    print(f"  sub_mat: {len(r.get('sub_mat',[]))} строк")
    print(f"  comment: {r.get('comment','')[:80]}")
    print(f"  price_check: {r.get('price_check','')}")
