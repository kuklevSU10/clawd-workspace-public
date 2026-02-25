import json

with open(r'C:\Users\kuklev.d.s\clawd\tools\gemini_rematch_results.json', encoding='utf-8') as f:
    data = json.load(f)

print("=== Gemini Rematch Results ===\n")
for d in data:
    name = d['name'][:50] + '...' if len(d['name']) > 50 else d['name']
    match = d['gemini_match'][:60] + '...' if d['gemini_match'] and len(d['gemini_match']) > 60 else d['gemini_match']
    print(f"{d['num']}: {name}")
    print(f"  -> {match or 'NO MATCH'}")
    print()
