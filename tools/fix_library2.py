import json
from pathlib import Path
from datetime import datetime

library_path = Path(r"C:\Users\kuklev.d.s\clawd\skills\notebooklm\data\library.json")

# Original data from antigravity
original_notebooks = [
    {"name": "305. Поликлиника (ASTERUS)", "url": "https://notebooklm.google.com/notebook/e394e2ea-346c-4115-b629-b97dac7e70f4"},
    {"name": "295. ЖК MYPRIORITY Dubrovka (ГК Гранель)", "url": "https://notebooklm.google.com/notebook/ea0378f6-cbc0-4c6b-b83c-ca784935727a"},
    {"name": "298. ЖК Сокольники (АЙСОРС)", "url": "https://notebooklm.google.com/notebook/14031fad-beb4-4c94-a5da-0de711a1db12"},
    {"name": "306. ЖК Муза (Мангазея)", "url": "https://notebooklm.google.com/notebook/fe3fc7c2-100b-427d-8a84-d6c93c41db3e"},
    {"name": "RLM Agent: AI Analytics", "url": "https://notebooklm.google.com/notebook/708394b8-3c7c-4cef-bfc0-454184d74f92"},
    {"name": "Project Panopticon", "url": "https://notebooklm.google.com/notebook/30414bfc-0806-4135-bf9f-449756f5a383"},
    {"name": "OpenClaw Bot and n8n", "url": "https://notebooklm.google.com/notebook/45048f93-7368-4a95-a693-147daad26056"},
    {"name": "306. ЖК Муза 2", "url": "https://notebooklm.google.com/notebook/c9b7840b-c52a-4000-a745-c252b700bf38"},
    {"name": "Guarantee Form", "url": "https://notebooklm.google.com/notebook/8b1d2368-449b-4bfc-abfa-5465b3a27981"},
    {"name": "308. Дом Дау", "url": "https://notebooklm.google.com/notebook/89526c8e-e87b-4d3e-bff7-f9d2526c1c74"},
    {"name": "299. Квартал на воде", "url": "https://notebooklm.google.com/notebook/93322906-3dfc-40dd-8b26-04fe72a8c14d"},
    {"name": "302. Гостиница Тверская", "url": "https://notebooklm.google.com/notebook/4a98f41e-c998-44b0-b417-fb026968b9c2"},
    {"name": "304. Sezar Tower", "url": "https://notebooklm.google.com/notebook/b98389b4-05e5-4052-aae4-77dc9853cc0c"},
]

new_notebooks = {}
for i, nb in enumerate(original_notebooks):
    notebook_id = f"nb-{i+1:03d}"
    new_notebooks[notebook_id] = {
        'id': notebook_id,
        'url': nb['url'],
        'name': nb['name'],
        'description': '',
        'topics': [],
        'content_types': [],
        'use_cases': [],
        'tags': [],
        'use_count': 0,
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

print(f"Created library with {len(new_notebooks)} notebooks")
