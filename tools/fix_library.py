import json
from pathlib import Path
from datetime import datetime

library_path = Path(r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\data\library.json")

with open(library_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

# Current format: {"notebooks": [{...}, {...}]}
# Required format: {"notebooks": {"id1": {...}, "id2": {...}}}

old_notebooks = data.get('notebooks', [])
new_notebooks = {}

for nb in old_notebooks:
    # Generate ID from name
    name = nb.get('name', 'unknown')
    notebook_id = name.lower().replace(' ', '-').replace('_', '-')
    notebook_id = ''.join(c for c in notebook_id if c.isalnum() or c == '-')[:50]
    
    # Ensure unique ID
    base_id = notebook_id
    counter = 1
    while notebook_id in new_notebooks:
        notebook_id = f"{base_id}-{counter}"
        counter += 1
    
    new_notebooks[notebook_id] = {
        'id': notebook_id,
        'url': nb.get('url', ''),
        'name': name,
        'description': nb.get('description', ''),
        'topics': nb.get('topics', []),
        'content_types': nb.get('content_types', []),
        'use_cases': nb.get('use_cases', []),
        'tags': nb.get('tags', []),
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat()
    }

new_data = {
    'notebooks': new_notebooks,
    'active_notebook_id': None,
    'updated_at': datetime.now().isoformat()
}

with open(library_path, 'w', encoding='utf-8') as f:
    json.dump(new_data, f, indent=2, ensure_ascii=False)

print(f"Converted {len(new_notebooks)} notebooks to new format")
for nb_id in new_notebooks:
    print(f"  - {nb_id}: {new_notebooks[nb_id]['name']}")
