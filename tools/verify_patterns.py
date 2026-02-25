import json
from pathlib import Path
from collections import Counter

PATTERNS_FILE = Path(r'C:\Users\kuklev.d.s\clawd\projects\revit-openclaw\bim-semantic-layer\global_patterns.json')

# JSON validity
try:
    with open(PATTERNS_FILE, encoding='utf-8') as f:
        data = json.load(f)
    print("[OK] JSON is valid", flush=True)
except Exception as e:
    print(f"[ERROR] JSON invalid: {e}", flush=True)
    exit(1)

pats = data['patterns']
print(f"[OK] Total patterns: {len(pats)}", flush=True)

# Check required fields
required = {'id', 'label', 'group', 'keywords', 'unit', 'categories', 'priority'}
errors = []
for p in pats:
    missing = required - set(p.keys())
    if missing:
        errors.append(f"  {p['id']}: missing {missing}")
if errors:
    print(f"[WARN] {len(errors)} patterns with missing fields:")
    for e in errors:
        print(e)
else:
    print(f"[OK] All patterns have required fields", flush=True)

# Check duplicate IDs
ids = [p['id'] for p in pats]
dupes = [id_ for id_, cnt in Counter(ids).items() if cnt > 1]
if dupes:
    print(f"[WARN] Duplicate IDs: {dupes}", flush=True)
else:
    print(f"[OK] No duplicate IDs", flush=True)

# Group summary
print("\n[GROUPS]", flush=True)
groups = Counter(p['group'] for p in pats)
top_groups = Counter(p['group'].split('.')[0] for p in pats)
for grp, cnt in sorted(top_groups.items()):
    print(f"  {grp}: {cnt}", flush=True)

# Unit distribution
units = Counter(p['unit'] for p in pats)
print(f"\n[UNITS] {dict(units)}", flush=True)

print(f"\n[COMPLETE] global_patterns.json expanded from 77 to {len(pats)} patterns", flush=True)
