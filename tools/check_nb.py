import json
with open('C:/Users/kuklev.d.s/clawd/skills/notebooklm/data/library.json', encoding='utf-8') as f:
    lib = json.load(f)
nb = lib['notebooks'].get('nb-004', {})
print(f"ID: {nb.get('id')}")
print(f"Name: {nb.get('name')}")
print(f"Resource: {nb.get('resource_name', 'N/A')}")
