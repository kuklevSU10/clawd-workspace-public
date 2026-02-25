import json

with open(r'C:\Users\kuklev.d.s\clawd\tools\no_match_report.json', encoding='utf-8') as f:
    data = json.load(f)

print(f"Total no-match positions: {len(data)}")
print("\nFirst 10:")
for d in data[:10]:
    name = d['name'][:60] + '...' if len(d['name']) > 60 else d['name']
    print(f"  {d['num']}: {name} (score: {d['score']})")
